"""Measure Ruby source, native wrapper and C++ control coverage on macOS with LLVM."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess

TESTS = Path(__file__).resolve().parent
STUDY = TESTS.parent
NATIVE = STUDY.parents[2] / "cpp/native/rank_raster.cpp"
EXT = STUDY / "ext/packed_rank_ext.c"
CHALLENGE = STUDY / "challenge.cpp"
FLAGS = ["-fprofile-instr-generate", "-fcoverage-mapping"]


def tool(name):
    return shutil.which(name) or subprocess.check_output(["xcrun", "-f", name], text=True).strip()


def run(ruby, output, report):
    output.mkdir(parents=True, exist_ok=False)
    cmd = lambda args, **kw: subprocess.run(args, cwd=output, check=True, **kw)
    cmd([ruby, str(STUDY / "ext/extconf.rb")])
    cmd(["make", "CFLAGS=-O0 -g -fPIC " + " ".join(FLAGS), "DLDFLAGS=-fprofile-instr-generate -Wl,-undefined,dynamic_lookup"])
    extension, = output.glob("packed_rank_ext.bundle")
    shared = output / "librr.dylib"
    cmd(["clang++", "-std=c++17", "-O0", "-g", "-fPIC", "-shared", *FLAGS, "-DRR_BENCHMARK",
         str(NATIVE), str(CHALLENGE), "-o", shared])
    native_test = output / "test-challenge"
    cmd(["clang++", "-std=c++20", "-O1", "-g", str(STUDY / "test_challenge.cpp"), shared, "-o", native_test])
    abi_test = output / "test-abi"
    cmd(["clang++", "-std=c++17", "-O0", "-g", *FLAGS, "-DRR_BENCHMARK", str(TESTS / "test_abi.cpp"),
         str(NATIVE), str(CHALLENGE), "-o", abi_test])
    existing_test = output / "test-shipped-kernel"
    cmd(["clang++", "-std=c++17", "-O1", str(NATIVE.parent / "test_native.cpp"), shared, "-o", existing_test])
    env = dict(os.environ, LLVM_PROFILE_FILE=str(output/"native-%m.profraw"),
               RANK_RUBY_EXTENSION=str(extension), RANK_RUBY_LIBRARY=str(shared),
               RANK_COVERAGE_OUTPUT=str(output/"ruby.json"))
    for test_binary in (native_test, existing_test, abi_test):
        cmd([test_binary], env=env)
    cmd([ruby, str(TESTS / "ruby_coverage.rb")], env=env)
    cmd([ruby, "-S", "rspec", str(TESTS / "native_status_spec.rb")], env=env)
    raw = sorted(output.glob("native-*.profraw"))
    cmd([tool("llvm-profdata"), "merge", "-sparse", *raw, "-o", "profile.data"])
    cmdline = [tool("llvm-cov"), "export", str(extension), "-object", str(shared), "-instr-profile", "profile.data",
               str(EXT), str(CHALLENGE), str(NATIVE)]
    export = json.loads(cmd(cmdline, stdout=subprocess.PIPE).stdout)
    rows = []
    for entry in export["data"][0]["files"]:
        f = Path(entry["filename"]).resolve()
        if f not in (EXT, CHALLENGE, NATIVE):
            continue
        metrics = entry["summary"]
        rows.append([f.name, "LLVM source-based coverage", metrics["lines"]["covered"], metrics["lines"]["count"],
                     metrics["branches"]["covered"], metrics["branches"]["count"]])
    if len(rows) != 3:
        raise ValueError(f"Expected three native file reports, got {rows}")
    rb = json.loads((output/"ruby.json").read_text())
    rows.append(["panel.rb","Ruby Coverage",*rb["lines"],*rb["branches"]])
    with report.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["file","instrumentation","lines_hit","lines_total","branches_hit","branches_total"])
        writer.writerows(sorted(rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ruby", type=Path, required=True)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    run(args.ruby.resolve(), args.build.resolve(), args.report.resolve())
