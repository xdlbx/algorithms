"""Measure C++ CTest and Rust unit-test coverage in the public implementation files."""

import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import tempfile


def run(cmd, env=None, **kw):
    return subprocess.run(cmd, check=True, text=True, env=env, **kw)


def output(cmd, **kw):
    return run(cmd, stdout=subprocess.PIPE, **kw).stdout.strip()


def merge(tool, work):
    prof = work / "merged.profdata"
    run([tool, "merge", "-sparse", *work.glob("*.profraw"), "-o", prof])
    return prof


def tally(lines, file, test_starts=None):
    state = False
    arr = []
    branches = []
    for line in lines.splitlines():
        if line.startswith("SF:"):
            state = Path(line[3:]).resolve() == file.resolve()
        elif state and line.startswith("DA:"):
            number, hits, *_ = line[3:].split(",")
            if not test_starts or int(number) < test_starts:
                arr.append(int(hits) > 0)
        elif state and line.startswith("BRDA:"):
            number, _, _, hits = line[5:].split(",")
            if not test_starts or int(number) < test_starts:
                branches.append(hits != "-" and int(hits) > 0)
    return (
        len(arr),
        sum(arr),
        len(branches) if branches else "",
        sum(branches) if branches else "",
    )


def main(repo, dest):
    rustc = os.getenv("RUSTC", "rustc")
    sysroot = Path(output([rustc, "--print", "sysroot"]))
    host = next(
        l.split(": ", 1)[1]
        for l in output([rustc, "-vV"]).splitlines()
        if l.startswith("host:")
    )
    llvm = sysroot / "lib/rustlib" / host / "bin"
    rows = []
    for proof in sorted(repo.glob("*/*/*.lean")):
        leaf = proof.parent
        for lang in ("cpp", "rust"):
            folder = leaf / lang
            if not folder.is_dir():
                continue
            with tempfile.TemporaryDirectory() as tmp:
                w = Path(tmp)
                env = dict(os.environ, LLVM_PROFILE_FILE=str(w / "coverage-%p.profraw"))
                if lang == "cpp":
                    cmake = os.environ.get("CMAKE", "cmake")
                    run(
                        [
                            cmake,
                            "-S",
                            folder,
                            "-B",
                            w / "build",
                            "-DBUILD_TESTING=ON",
                            "-DCMAKE_CXX_FLAGS=-fprofile-instr-generate -fcoverage-mapping",
                        ]
                    )
                    run([cmake, "--build", w / "build"])
                    run(
                        [
                            os.getenv("CTEST", "ctest"),
                            "--test-dir",
                            w / "build",
                            "--output-on-failure",
                        ],
                        env=env,
                    )
                    binary = w / "build" / (leaf.name.replace("-", "_") + "_test")
                    data = merge(os.getenv("LLVM_PROFDATA", "llvm-profdata"), w)
                    out = output(
                        [
                            os.getenv("LLVM_COV", "llvm-cov"),
                            "export",
                            "-format=lcov",
                            binary,
                            f"-instr-profile={data}",
                        ]
                    )
                    for header in sorted(folder.glob("*.hpp")):
                        rows.append((leaf.name, lang, header.name, *tally(out, header)))
                else:
                    src = folder / "src/lib.rs"
                    binary = w / "tests"
                    run(
                        [
                            rustc,
                            "--edition=2021",
                            "-C",
                            "instrument-coverage",
                            "--test",
                            src,
                            "-o",
                            binary,
                        ]
                    )
                    run([binary], env=env)
                    data = merge(llvm / "llvm-profdata", w)
                    out = output(
                        [
                            llvm / "llvm-cov",
                            "export",
                            "-format=lcov",
                            binary,
                            f"-instr-profile={data}",
                        ]
                    )
                    test_starts = next(
                        (
                            i
                            for i, line in enumerate(src.read_text().splitlines(), 1)
                            if line.strip() == "#[cfg(test)]"
                        ),
                        None,
                    )
                    rows.append(
                        (leaf.name, lang, "src/lib.rs", *tally(out, src, test_starts))
                    )
    with dest.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            "algorithm language file lines hit_lines branches hit_branches".split()
        )
        writer.writerows(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    main(Path(__file__).resolve().parents[5], args.output)
