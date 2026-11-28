"""Replay the paired Clock Repair screen from the two frozen worker CSVs."""

from collections import Counter
import csv
from pathlib import Path
from statistics import median
import sys

CONTROLS = {"merge_point", "merge_group", "numpy", "pandas", "polars", "python"}
CANDIDATES = ("clock_group", "clock_point", "vector_clock")


def summarize(directory, output):
    summary = csv.writer(output, lineterminator="\n")
    summary.writerow(["worker", "month", "observed", "queries", "clock", "neighbor", "binary", "before",
                      "fastest_control", "clock_group_ratio", "clock_point_ratio", "vector_clock_ratio",
                      "clock_group_over_merge_group", "clock_group_over_clock_point"])
    for worker in ("A", "B"):
        with (directory / f"{worker}.csv").open() as source:
            rows = list(csv.DictReader(source))
        assert len(rows) == 8 * 9 * 9 and {row["worker"] for row in rows} == {worker}
        paired, group_passes = [], []
        for month in range(1, 9):
            ratios, winners = [], Counter()
            for round_no in range(9):
                pairs = [r for r in rows if int(r["month"]) == month and int(r["round"]) == round_no]
                results = {row["method"]: float(row["elapsed_ns"]) for row in pairs}
                assert len(pairs) == len(results) == 9 and set(results) == CONTROLS.union(CANDIDATES)
                assert min(results.values()) > 0
                keys = ["observed", "queries", "clock", "neighbor", "binary", "before"]
                fixture = tuple(int(pairs[0][k]) for k in keys)
                assert all(tuple(int(row[k]) for k in keys) == fixture for row in pairs)
                assert sum(fixture[2:]) == fixture[1]
                winner = min(sorted(CONTROLS), key=results.__getitem__)
                winners[winner] += 1
                best = results[winner]
                group = results["clock_group"]
                ratios.append([*(results[name] / best for name in CANDIDATES),
                               group / results["merge_group"], group / results["clock_point"]])
            paired.extend(r[0] for r in ratios)
            medians = [median(column) for column in zip(*ratios)]
            group_passes.append(medians[0] < 1)
            summary.writerow([worker, month, *fixture, winners.most_common(1)[0][0],
                              *(f"{ratio:.8f}" for ratio in medians)])
        ratio = median(paired)
        print(f"{worker}: median paired ratio {ratio:.8f}, {sum(group_passes)}/8 months faster, "
              f"qualified={ratio <= 0.90 and all(group_passes)}", file=sys.stderr)


if __name__ == "__main__":
    summarize(Path(sys.argv[1]), sys.stdout)
