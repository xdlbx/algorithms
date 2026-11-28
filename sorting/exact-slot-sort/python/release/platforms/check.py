"""Exercise the shipped Rust and pure Python suites on a verified native host."""
import argparse
import ctypes
import hashlib
import importlib
import json
import os
from pathlib import Path
import platform
import re
import struct
import subprocess
import sys
import tempfile
import tomllib
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
PORTS = tuple("sorting/" + s for s in
              ("any-spacing-pair-sort", "exact-slot-sort", "mean-width-pair-sort", "one-spill-sort", "twin-bucket-sort")) + tuple(
    "intervals/" + s for s in ("anchor-mask-counter", "cadence-fold-counter", "peak-pair-profile", "phase-window-counter", "rank-raster-profile"))
LABELS = {"ubuntu-24.04": "X64", "ubuntu-24.04-arm": "ARM64", "windows-2025": "X64",
          "windows-11-arm": "ARM64", "macos-15-intel": "X64", "macos-15": "ARM64"}
ARCH = {"amd64": "X64", "x86_64": "X64", "arm64": "ARM64", "aarch64": "ARM64"}
PE = {0x8664: "X64", 0xAA64: "ARM64"}
SKIP_NATIVE = "test_rank_raster_profile.RankRasterTest.test_native_adapter"
SUMMARY = re.compile(r"^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored; (\d+) measured; (\d+) filtered out;", re.M)


def need(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(cmd, *, cwd=None, env=None):
    proc = subprocess.run(cmd, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
    if proc.returncode:
        print(proc.stdout, flush=True)
        raise RuntimeError(f"{cmd} returned {proc.returncode}")
    return proc.stdout


def git(*args):
    # Runner checkouts may be shallow; the complete current tree is sufficient.
    return run(["git", "-c", "core.quotepath=false", "-C", str(ROOT), *args]).strip()


def executable_arch(path):
    with path.open("rb") as f:
        h = f.read(64)
        if h[:2] == b"MZ":
            f.seek(struct.unpack_from("<I", h, 60)[0])
            sig, machine = struct.unpack("<4sH", f.read(6))
            need(sig == b"PE\0\0", "Wrong PE magic")
            return PE[machine]
        if h[:4] == b"\x7fELF":
            need(h[4:6] == b"\x02\x01", "Expected 64-bit little-endian ELF")
            return {62: "X64", 183: "ARM64"}[struct.unpack_from("<H", h, 18)[0]]
        need(h[:4] == b"\xcf\xfa\xed\xfe", "Expected thin 64-bit Mach-O test executable")
        return {0x01000007: "X64", 0x0100000C: "ARM64"}[struct.unpack_from("<I", h, 4)[0]]


def host():
    arch = ARCH[platform.machine().lower()]
    python = Path(sys.executable).resolve()
    need(platform.python_implementation() == "CPython" and struct.calcsize("P") == 8 and sys.version_info >= (3, 11),
         "A native 64-bit CPython 3.11+ interpreter is required")
    if os.name == "nt":
        proc, native = ctypes.c_ushort(), ctypes.c_ushort()
        ok = ctypes.windll.kernel32.IsWow64Process2(ctypes.c_void_p(-1), ctypes.byref(proc), ctypes.byref(native))
        need(ok and proc.value == 0 and PE[native.value] == arch == executable_arch(python),
             "Windows interpreter is translated or has the wrong native PE architecture")
        evidence = f"IsWow64Process2 native={native.value:#x}, process={proc.value:#x}; PE={arch}"
    elif platform.system() == "Darwin":
        translated = subprocess.run(["sysctl", "-in", "sysctl.proc_translated"], capture_output=True, text=True)
        need(translated.stdout.strip() != "1", "Refusing Rosetta-translated interpreter")
        slices = run(["lipo", "-archs", str(python)]).split()
        need(arch in {ARCH.get(s.lower()) for s in slices}, "Running interpreter is missing the selected Mach-O slice")
        evidence = "Mach-O=" + ",".join(slices) + "; uname=" + platform.machine() + "; no Rosetta translation"
    else:
        need(platform.system() == "Linux" and executable_arch(Path("/proc/self/exe")) == arch, "Wrong Linux interpreter/host")
        evidence = "ELF=" + arch + "; uname=" + platform.machine()
    need(arch == os.environ.get("OBSERVED_RUNNER_ARCH", arch) == os.environ.get("EXPECTED_ARCH", arch),
         "Runner, matrix and native host architectures disagree")
    return arch, evidence


def msvc(tmp, arch, env):
    # Preserve the command prompt's case-insensitive environment and use native MSVC link.exe.
    name = "arm64" if arch == "ARM64" else "x64"
    # os.environ retains Windows' case-insensitive lookup. dict(os.environ)
    # emits uppercase keys, so looking up mixed-case names on that copy misses VS.
    roots = {Path(os.environ[k]) for k in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432") if k in os.environ}
    found = []
    for root in roots:
        for vc in root.glob("Microsoft Visual Studio/*/*/VC"):
            for linker in vc.glob(f"Tools/MSVC/*/bin/Host{name}/{name}/link.exe"):
                found.append((tuple(map(int, linker.parents[3].name.split("."))), linker, vc))
    need(found, f"Missing native {name} MSVC linker")
    version, linker, vc = max(found)
    need(executable_arch(linker) == arch, "MSVC linker executable architecture differs")
    cmd = tmp / "vcvars.cmd"
    setup = vc / "Auxiliary/Build/vcvarsall.bat"
    cmd.write_text(f'@echo off\ncall "{setup}" {name} >nul\nif errorlevel 1 exit /b 1\nset\n')
    for line in run(["cmd", "/d", "/c", cmd.name], cwd=tmp).splitlines():
        k, sep, v = line.partition("=")
        if k and sep:
            env[k.upper()] = v
    env["PATH"] = str(linker.parent) + os.pathsep + env["PATH"]
    return ".".join(map(str, version))


def test_module(port):
    return "test_counter" if port in ("intervals/phase-window-counter", "intervals/anchor-mask-counter") else (
        "test_" + port.split("/")[1].replace("-", "_"))


def python_child(port):
    folder = ROOT / port / "python"
    sys.path.insert(0, str(folder))
    name = test_module(port)
    module = importlib.import_module(name)
    need(Path(module.__file__).resolve() == folder / (name + ".py"), f"Loaded a foreign test module for {port}")
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    skipped = sorted(test.id() for test, reason in result.skipped)
    expected_skips = [SKIP_NATIVE] if port == "intervals/rank-raster-profile" else []
    need(result.wasSuccessful() and result.testsRun > len(skipped) and skipped == expected_skips
         and not result.expectedFailures, f"Failed, empty or unexpectedly skipped suite in {port}")
    print("PYTHON_TEST " + json.dumps({"passed": result.testsRun - len(skipped), "skipped": skipped}))


def source_identity(port, lang):
    folder = ROOT / port / lang
    manifest = "Cargo.toml" if lang == "rust" else "pyproject.toml"
    f = folder / manifest
    meta = tomllib.loads(f.read_text(encoding="utf-8"))
    if lang == "rust":
        files = [f, folder / "Cargo.lock", *(folder / "src").rglob("*.rs"), *(folder / "tests").rglob("*.rs")]
        if (folder / "build.rs").is_file():
            files.append(folder / "build.rs")
        pkg = meta["package"]
    else:
        pkg = meta["project"]
        files = [f, *(folder / (m + ".py") for m in meta["tool"]["setuptools"]["py-modules"]),
                 folder / (test_module(port) + ".py")]
        if port.startswith("sorting/"):
            common = ROOT / "sorting/exact-slot-sort/python/benchmarks"
            files.extend([folder / "sorter.py", *(common / n for n in ("sorter_behavior.py", "check.py", "support.py"))])
        if port == "intervals/phase-window-counter":
            files.extend([folder / "counter.py", folder / "baselines.py"])
    # Windows git may materialize text as CRLF. Compare the actual tested bytes, normalized
    # to Git LF, to their immutable blob IDs before computing a cross-platform source identity.
    entries = []
    for p in sorted(set(files)):
        rel = p.relative_to(ROOT).as_posix()
        payload = p.read_bytes().replace(b"\r\n", b"\n")
        identity = hashlib.sha1(f"blob {len(payload)}\0".encode() + payload).hexdigest()
        entries.append((rel, identity))
        if p == f:
            manifest_digest = hashlib.sha256(payload).hexdigest()
    inventory = git("ls-tree", "-r", "HEAD", "--", *(p for p, _ in entries))
    actual = {line.split("\t", 1)[1]: line.split("\t", 1)[0].split()[2] for line in inventory.splitlines()}
    need(actual == dict(entries), f"Tested source differs from commit for {port}/{lang}")
    source_digest = hashlib.sha256(json.dumps(entries, separators=(",", ":")).encode()).hexdigest()
    return {"version": pkg["version"], "manifest_sha256": manifest_digest, "sources_sha256": source_digest}


def cargo_counts(text):
    outcomes = [[int(v) for v in m] for m in SUMMARY.findall(text)]
    need(outcomes and all(failed == measured == filtered == 0 for passed, failed, ignored, measured, filtered in outcomes),
         "Cargo did not report complete passing test-harness totals")
    return sum(p for p, *_ in outcomes), sum(x[2] for x in outcomes)


def rust_suite(port, triple, arch, cargo, env):
    folder = ROOT / port / "rust"
    cmd = [*cargo, "test", "--locked", "--offline", "--release", "--target", triple]
    output = run([*cmd, "--lib", "--tests", "--message-format=json"], cwd=folder, env=env)
    executables = set()
    for line in output.splitlines():
        if line.startswith("{"):
            message = json.loads(line)
            if message.get("reason") == "compiler-artifact" and message.get("profile", {}).get("test") and message.get("executable"):
                executables.add(Path(message["executable"]))
    # Test-binary file headers establish that native code really executed, independent of a target name.
    need(executables and all(executable_arch(p) == arch for p in executables), "Missing or nonnative test executable")
    total, ignored = cargo_counts(output)
    need(total > 0, "Cargo ran no tests")
    doc, doc_ignored = cargo_counts(run([*cmd, "--doc"], cwd=folder, env=env))
    return dict(passed=total, ignored=ignored, doc_passed=doc, doc_ignored=doc_ignored,
                native_test_executables=len(executables))


def panel(tmp):
    arch, evidence = host()
    env = dict(os.environ)
    for key in ("PYTHONOPTIMIZE", "RR_NATIVE", "PUBLIC_MWPS", "RUSTC", "RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS"):
        env.pop(key, None)
    need(sys.flags.optimize == 0, "Tests require active Python assertions")
    env["CARGO_TARGET_DIR"] = str(tmp / "targets")
    triple = ("aarch64" if arch == "ARM64" else "x86_64") + "-" + (
        {"Linux": "unknown-linux-gnu", "Darwin": "apple-darwin", "Windows": "pc-windows-msvc"}[platform.system()])
    linker = msvc(tmp, arch, env) if os.name == "nt" else None
    toolchain = env.get("PLATFORM_RUST_TOOLCHAIN", "stable-" + triple)
    frontend = ["rustup", "run", toolchain]
    if subprocess.run([*frontend, "rustc", "-vV"], env=env, capture_output=True).returncode:
        run(["rustup", "toolchain", "install", toolchain, "--profile", "minimal"], env=env)
    compiler = run([*frontend, "rustc", "-vV"], env=env)
    need("host: " + triple in compiler.splitlines(), "Rust compiler host is not native")
    cargo = [*frontend, "cargo"]
    cargo_version = run([*cargo, "--version"], env=env).strip()
    # This package alone lists an optional registry dependency. Fetch its locked public
    # dependencies once. Each actual test invocation is offline and uses default features.
    run([*cargo, "fetch", "--locked", "--target", triple],
        cwd=ROOT / "intervals/phase-window-counter/rust", env=env)
    receipt = dict(label=env.get("PLATFORM_LABEL", "local"), arch=arch, runner_arch=env.get("OBSERVED_RUNNER_ARCH", arch),
                   os=platform.platform(), python=platform.python_version(), python_arch=arch, python_probe=evidence,
                   compiler=compiler.splitlines()[0], cargo=cargo_version, target=triple, linker=linker,
                   commit=git("rev-parse", "HEAD"), run=env.get("GITHUB_RUN_ID"), attempt=env.get("GITHUB_RUN_ATTEMPT"),
                   python_ports={}, rust_ports={})
    need(receipt["commit"] == env.get("GITHUB_SHA", receipt["commit"]), "Unexpected checked-out revision")
    for port in PORTS:
        py = source_identity(port, "python")
        logs = run([sys.executable, "-B", str(HERE / "check.py"), "--python-suite", port], env=env)
        py.update(json.loads(next(line.removeprefix("PYTHON_TEST ") for line in logs.splitlines() if line.startswith("PYTHON_TEST "))))
        receipt["python_ports"][port] = py
        rs = source_identity(port, "rust")
        rs.update(rust_suite(port, triple, arch, cargo, env))
        receipt["rust_ports"][port] = rs
        print(f"{port}: Rust {rs['passed']} tests, {rs['doc_passed']} doctests; Python {py['passed']} tests passed, {len(py['skipped'])} skipped", flush=True)
    print("CATALOG_RECEIPT " + json.dumps(receipt, separators=(",", ":"), sort_keys=True), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python-suite", choices=PORTS, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.python_suite:
        python_child(args.python_suite)
    else:
        with tempfile.TemporaryDirectory() as scratch:
            panel(Path(scratch))


if __name__ == "__main__":
    main()
