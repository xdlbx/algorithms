"""Test the two pinned public release archives using native downstream consumers."""
import argparse
from collections import Counter
import ctypes
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import random
import shutil
import struct
import subprocess
import tarfile
import tempfile
from urllib.request import Request, urlopen
import zipfile

HERE = Path(__file__).resolve().parent
REMOTE = "https://github.com/xdlbx/algorithms"
RELEASE_REVISION = "8aef98de9e5f396d6568c4cc1c8ae87d23045a05"
TAG_OBJECTS = {
    "rank-raster-profile-cpp-v0.1.0": "674e409e269c50c7cd06750d163cdbd3f3c90d04",
    "rank-raster-profile-rust-v0.1.0": "f777e9e235c451cb6435abe8e90862bf1d5a9cc6",
}
PINS = {
    "cpp": ("732a8e072c0fd6804c53f911cf0a444235fa36a011711c0af86cf484f054e9e5",
            "rank-raster-profile-0.1.0-headers.zip",
            "5450e06d67bb95b149d9c5ee1886b934f31f227790ed1bc242a58ad830ba350e"),
    "rust": ("998d7b9520b0bb2781a53206b56937dc7e92f6ec49e0d2071f7c6e4f611b62df",
             "rank-raster-profile-0.1.0.crate",
             "1830016f2c8b3605670144082eb0715932853596db8490192073c9f4459e79e1"),
}
ARCH = {"x86_64": "X64", "amd64": "X64", "arm64": "ARM64", "aarch64": "ARM64"}
PE = {0x8664: "X64", 0xAA64: "ARM64"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def releases(tmp, assets):
    if assets is None:
        expected = {f"refs/tags/{tag}": sha for tag, sha in TAG_OBJECTS.items()}
        expected.update({f"refs/tags/{tag}^{{}}": RELEASE_REVISION for tag in TAG_OBJECTS})
        refs = output(["git", "ls-remote", "--exit-code", REMOTE, *expected], timeout=30)
        actual = dict(line.split("\t", 1)[::-1] for line in refs.splitlines())
        need(actual == expected, "Rank Raster release tags differ from the published tag pins")
    release_ids = {}
    for lang, (outer, member, inner) in PINS.items():
        tag = f"rank-raster-profile-{lang}-v0.1.0"
        filename = tag + ".zip"
        if assets:
            data = (assets / filename).read_bytes()
        else:
            url = f"{REMOTE}/releases/download/{tag}/{filename}"
            with urlopen(Request(url, headers={"User-Agent": "rank-raster-public-package-check/1"}), timeout=90) as f:
                data = f.read()
        need(digest(data) == outer, f"{tag} outer archive digest mismatch")
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            hashes = dict(line.split("  ", 1)[::-1] for line in z.read("SHA256SUMS").decode().splitlines())
            need(set(hashes) == set(z.namelist()) - {"SHA256SUMS"}, "incomplete release digest ledger")
            for name, sha in hashes.items():
                need(digest(z.read(name)) == sha, f"{tag} ledger: {name}")
            packed = z.read("packages/" + member)
        need(digest(packed) == inner, f"{tag} inner package digest mismatch")
        if lang == "cpp":
            with zipfile.ZipFile(io.BytesIO(packed)) as z:
                z.extractall(tmp / "cpp")
        else:
            with tarfile.open(fileobj=io.BytesIO(packed), mode="r:gz") as z:
                # The entire input was authenticated above. Extract only plain package files.
                for m in z.getmembers():
                    path = Path(m.name)
                    need(m.isfile() and path.parts[0] == "rank-raster-profile-0.1.0" and ".." not in path.parts,
                         "unexpected crate member")
                    dest = tmp / path
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(z.extractfile(m).read())
        release_ids[lang] = {"tag": tag, "archive_sha256": outer, "package_sha256": inner}
    return release_ids


def binary_arch(path):
    with path.open("rb") as f:
        h = f.read(64)
        if h[:2] == b"MZ":
            f.seek(struct.unpack_from("<I", h, 60)[0])
            nt = f.read(6)
            need(nt[:4] == b"PE\0\0", "wrong PE header")
            return "PE", PE[struct.unpack_from("<H", nt, 4)[0]]
        if h[:4] == b"\x7fELF":
            need(h[4:6] == b"\x02\x01", "expected 64-bit little-endian ELF")
            return "ELF", {62: "X64", 183: "ARM64"}[struct.unpack_from("<H", h, 18)[0]]
        need(h[:4] == b"\xcf\xfa\xed\xfe", "expected a thin 64-bit Mach-O executable")
        return "Mach-O", {0x01000007: "X64", 0x0100000C: "ARM64"}[struct.unpack_from("<I", h, 4)[0]]


def execute(cmd, **kwargs):
    return subprocess.run(cmd, check=True, text=True, **kwargs)


def output(cmd, **kwargs):
    return execute(cmd, stdout=subprocess.PIPE, **kwargs).stdout.strip()


def host():
    machine = platform.machine()
    if os.name == "nt":
        native, process = ctypes.c_ushort(), ctypes.c_ushort()
        kernel = ctypes.windll.kernel32
        ok = kernel.IsWow64Process2(ctypes.c_void_p(-1), ctypes.byref(process), ctypes.byref(native))
        need(ok, "unable to query native Windows architecture")
        return PE[native.value], f"IsWow64Process2 native={native.value:#x}, python process={process.value:#x}"
    if platform.system() == "Darwin":
        translated = subprocess.run(["sysctl", "-in", "sysctl.proc_translated"], capture_output=True, text=True)
        need(translated.stdout.strip() != "1", "translated macOS interpreter")
    return ARCH[machine.lower()], machine


def windows_compiler(tmp, arch, env):
    name = "arm64" if arch == "ARM64" else "x64"
    roots = {Path(os.environ[k]) for k in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432") if k in os.environ}
    found = []
    for root in roots:
        for vc in root.glob("Microsoft Visual Studio/*/*/VC"):
            for compiler in vc.glob(f"Tools/MSVC/*/bin/Host{name}/{name}/cl.exe"):
                version = tuple(map(int, compiler.parents[3].name.split(".")))
                found.append((version, compiler, vc / "Auxiliary/Build/vcvarsall.bat"))
    need(found, f"missing native MSVC {name} toolset")
    version, compiler, setup = max(found)
    need(binary_arch(compiler) == ("PE", arch), "MSVC executable is not native")
    batch = tmp / "vcvars.cmd"
    batch.write_text(f'@echo off\ncall "{setup}" {name} >nul\nif errorlevel 1 exit /b 1\nset\n')
    settings = output(["cmd", "/d", "/c", "vcvars.cmd"], cwd=tmp, errors="replace")
    # Windows environment names are case-insensitive.
    for line in settings.splitlines():
        key, sep, value = line.partition("=")
        if key and sep:
            env[key.upper()] = value
    env["PATH"] = str(compiler.parent) + os.pathsep + env["PATH"]
    return compiler, "MSVC " + ".".join(map(str, version))


def cases():
    max_word = (1 << 64) - 1
    data = [([], 1), ([], 17), ([0, 0, 1, 3], 3), ([max_word] * 7, 5),
            ([0, 0, max_word - 2, max_word], 7), ([max_word - 3, max_word], 2)]
    rng = random.Random(1729)
    for i in range(120):
        n = rng.randrange(1, 65)
        limit = (4, 127, 100_000, 1 << 49)[i % 4]
        start = max_word - limit if i % 3 == 0 else 0
        data.append((sorted(start + rng.randrange(limit + 1) for _ in range(n)), 1 + rng.randrange(35)))
    rows, expected = [], []
    for ticks, w in data:
        hist = Counter(max(Counter((t - p) // w for t in ticks).values(), default=0) for p in range(w))
        expected.append(" ".join(f"{k}={v}" for k, v in sorted(hist.items())))
        rows.append(" ".join(map(str, (w, len(ticks), *ticks))))
    rows.append(f"{max_word} 0")
    expected.append(f"0={max_word}")
    return "\n".join(rows) + "\n", expected


def verify_binary(exe, arch, inputs, expected, env):
    fmt, actual = binary_arch(exe)
    need(actual == arch, f"{exe.name} executable has architecture {actual}")
    got = execute([exe], input=inputs, capture_output=True, env=env).stdout.splitlines()
    need(got and got[0] == arch, "consumer target macro does not match runner")
    need([line.strip() for line in got[1:]] == expected, f"{exe.name} differs from direct grid oracle")
    return {"format": fmt, "binary_arch": actual, "compiled_target_arch": got[0],
            "binary_sha256": digest(exe.read_bytes()), "profiles_checked": len(expected)}


def native_checks(tmp, arch, env):
    windows = os.name == "nt"
    cmd_arch = "aarch64" if arch == "ARM64" else "x86_64"
    os_target = {"Darwin": "apple-darwin", "Linux": "unknown-linux-gnu", "Windows": "pc-windows-msvc"}[platform.system()]
    triple = cmd_arch + "-" + os_target
    inputs, expected = cases()
    exe = tmp / ("consumer.exe" if windows else "consumer")
    test = tmp / ("upstream.exe" if windows else "upstream")
    if windows:
        cxx, version = windows_compiler(tmp, arch, env)
        def compile_one(src, dest):
            execute([cxx, "/nologo", "/std:c++20", "/EHsc", "/O2", "/I" + str(tmp / "cpp/include"),
                     str(src), "/Fe" + str(dest)], cwd=tmp, env=env)
    else:
        cxx = os.environ.get("CXX", "c++")
        target = output([cxx, "-dumpmachine"]).split("-", 1)[0].lower()
        need(ARCH[target] == arch, f"unexpected C++ compiler target {target}")
        version = output([cxx, "--version"]).splitlines()[0]
        def compile_one(src, dest):
            execute([cxx, "-std=c++20", "-O2", "-I", tmp / "cpp/include", src, "-o", dest], cwd=tmp, env=env)
    compile_one(HERE / "consumer.cpp", exe)
    cpp = verify_binary(exe, arch, inputs, expected, env)
    compile_one(tmp / "cpp/test.cpp", test)
    need(binary_arch(test)[1] == arch, "package C++ test binary target mismatch")
    cpp.update(compiler=version, upstream_tests=output([test], env=env))

    toolchain = "stable-" + triple
    probe = subprocess.run(["rustup", "run", toolchain, "rustc", "-vV"], env=env, capture_output=True)
    if probe.returncode:
        execute(["rustup", "toolchain", "install", toolchain, "--profile", "minimal"], env=env)
    rustinfo = output(["rustup", "run", toolchain, "rustc", "-vV"], env=env)
    need(f"host: {triple}" in rustinfo.splitlines(), "rustc host differs from native triple")
    cargo = ["rustup", "run", toolchain, "cargo"]
    crate = tmp / "rank-raster-profile-0.1.0"
    execute([*cargo, "test", "--locked", "--offline", "--release", "--target", triple], cwd=crate, env=env)
    app = tmp / "rust-consumer"
    (app / "src").mkdir(parents=True)
    shutil.copyfile(HERE / "consumer.rs", app / "src/main.rs")
    (app / "Cargo.toml").write_text('[package]\nname="native-consumer"\nversion="0.0.0"\nedition="2021"\n'
                                    '[dependencies]\nrank-raster-profile={path="../rank-raster-profile-0.1.0"}\n')
    execute([*cargo, "build", "--release", "--offline", "--target", triple], cwd=app, env=env)
    exe = app / "target" / triple / "release" / ("native-consumer.exe" if windows else "native-consumer")
    rust = verify_binary(exe, arch, inputs, expected, env)
    rust.update(compiler=rustinfo.splitlines()[0], compiler_host=triple, compiler_target=triple, upstream_tests="passed")
    return {"cpp": cpp, "rust": rust}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--assets", type=Path, help="use the two original outer ZIPs in this directory")
    p.add_argument("--verify-packages-only", action="store_true")
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as scratch:
        tmp = Path(scratch)
        packages = releases(tmp, args.assets)
        if args.verify_packages_only:
            print(json.dumps(packages, sort_keys=True))
            return
        arch, system_probe = host()
        expected = os.environ.get("EXPECTED_ARCH", arch)
        reported = os.environ.get("OBSERVED_RUNNER_ARCH", arch)
        need(arch == expected == reported, f"runner/OS mismatch: {reported}/{arch}/{expected}")
        env = dict(os.environ)
        env.pop("CARGO_TARGET_DIR", None)
        results = native_checks(tmp, arch, env)
        receipt = dict(status="passed", label=os.environ.get("PLATFORM_LABEL", "local"), arch=arch,
                       runner_arch=reported, os=platform.platform(), host_probe=system_probe,
                       run=os.environ.get("GITHUB_RUN_ID"), attempt=os.environ.get("GITHUB_RUN_ATTEMPT"),
                       commit=os.environ.get("GITHUB_SHA"), releases=packages, consumers=results)
        line = json.dumps(receipt, sort_keys=True, separators=(",", ":"))
        print("PLATFORM_RECEIPT " + line, flush=True)
        if dest := os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(dest, "a", encoding="utf-8") as summary:
                summary.write("### Native release consumers passed\n\n```json\n" + line + "\n```\n")


if __name__ == "__main__":
    main()
