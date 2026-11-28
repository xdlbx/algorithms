"""Instrument the actual Rust APIs during the full sorting and interval oracle corpora."""

import argparse
import csv
import os
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory
from compiled_coverage import merge, output, run, tally


def main(sorting_input, report):
    here = Path(__file__).resolve().parent
    repo = here.parents[4]
    rustc = os.getenv("RUSTC", "rustc")
    host = next(
        x.split(": ", 1)[1]
        for x in output([rustc, "-vV"]).splitlines()
        if x.startswith("host:")
    )
    llvm = Path(output([rustc, "--print", "sysroot"])) / "lib/rustlib" / host / "bin"
    rows = []
    for group in ("sorting", "intervals"):
        with TemporaryDirectory() as temp:
            w = Path(temp)
            flags = [
                rustc,
                "--edition=2021",
                "-C",
                "instrument-coverage",
                "-C",
                "opt-level=1",
            ]
            links = []
            implementations = sorted((repo / group).glob("*/rust/src/lib.rs"))
            for src in implementations:
                name = src.parents[2].name.replace("-", "_")
                rlib = w / f"lib{name}.rlib"
                run(
                    [*flags, "--crate-type=rlib", "--crate-name", name, src, "-o", rlib]
                )
                links += ["--extern", f"{name}={rlib}"]
            exe = w / "check"
            interval = (
                repo
                / "intervals/phase-window-counter/python/benchmarks/correctness-corpus"
            )
            reader = (
                here / "check_rust.rs" if group == "sorting" else interval / "reader.rs"
            )
            run([*flags, reader, *links, "-o", exe])
            env = dict(os.environ, LLVM_PROFILE_FILE=str(w / "corpus-%p.profraw"))
            if group == "sorting":
                # The reader checks the complete expected sequence and route before emitting a row.
                run([exe, sorting_input], env=env, stdout=subprocess.DEVNULL)
            else:
                defs = runpy.run_path(str(interval / "run.py"))

                def check(family, records, million=False):
                    defs["check_group"](
                        w,
                        {
                            "rust": [
                                "env",
                                "LLVM_PROFILE_FILE=" + env["LLVM_PROFILE_FILE"],
                                exe,
                            ]
                        },
                        family,
                        records,
                        million,
                    )

                for f in ("small", "irregular", "boundary_pairs"):
                    check(f, defs[f]())
                for family, data in defs["millions"]():
                    check(family, [data], True)
            prof = merge(llvm / "llvm-profdata", w)
            lcov = output(
                [
                    llvm / "llvm-cov",
                    "export",
                    "-format=lcov",
                    exe,
                    f"-instr-profile={prof}",
                ]
            )
            for src in implementations:
                lines, hit, _, _ = tally(lcov, src)
                assert lines > 0
                rows.append((src.parents[2].name, lines, hit))
    with report.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("algorithm", "instrumented_lines", "hit_lines"))
        writer.writerows(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("sorting_corpus", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    main(a.sorting_corpus.resolve(), a.output)
