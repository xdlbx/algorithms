"""Describe JIT and representation effects separately from the registered release test."""
import argparse
from pathlib import Path
from statistics import median

from analyze import read_measurements, write_csv
from design import CANDIDATE, COMPILED, HERE, MONTH, WORKERS


def compare(raw, fixtures, output):
    rows = []
    for repetition in WORKERS:
        for stage in MONTH:
            jit, _, _ = read_measurements(raw / f"pypy-jit-{repetition}-{stage}.csv.gz",
                                           "pypy-jit", repetition, stage, fixtures)
            off, _, _ = read_measurements(raw / f"pypy-nojit-{repetition}-{stage}.csv.gz",
                                           "pypy-nojit", repetition, stage, fixtures)
            for date, samples in sorted(jit.items()):
                times = {name: median(row[0] for row in batches) for name, batches in samples.items()}
                off_time = median(row[0] for row in off[date][CANDIDATE])
                fastest_native = min((*COMPILED, "native-rank"), key=lambda name: (times[name], name))
                comparisons = (
                    ("rank-jit-vs-jit-off", CANDIDATE, "pure-rank-jit-off", off_time),
                    ("rank-vs-native-api", CANDIDATE, fastest_native, times[fastest_native]),
                    ("rolling-vs-native-api", "rolling-frequency", fastest_native, times[fastest_native]),
                )
                for comparison, method, rival, baseline in comparisons:
                    ratio = times[method] / baseline
                    rows.append(dict(worker=repetition, stage=stage, date=date, comparison=comparison,
                                     method=method, rival=rival, method_ns=float(times[method]),
                                     rival_ns=float(baseline), ratio_numerator=ratio.numerator,
                                     ratio_denominator=ratio.denominator, ratio=float(ratio)))
    write_csv(output, rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=HERE / "raw")
    parser.add_argument("--fixtures", type=Path, default=HERE / "fixtures")
    parser.add_argument("--output", type=Path, default=HERE / "diagnostics.csv")
    args = parser.parse_args()
    compare(args.raw, args.fixtures, args.output)
