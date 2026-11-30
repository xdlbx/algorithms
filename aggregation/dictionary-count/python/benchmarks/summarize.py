"""Replay all registered paired comparisons and the clock-resolution gate."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import median

METHODS = {"prepared": {"adaptive", "arrow", "arrow_codes", "duckdb", "python", "scalar", "vector", "positive"},
           "raw": {"adaptive", "arrow", "duckdb", "python", "direct"}}
GROUPS = ("cash", "mixed", "except_cash")
SLICES = ("head", "middle", "tail")
FIELDS = ("worker", "boundary", "group", "control", "pairs", "median_ratio", "median_saved_ns",
          "median_candidate_ns", "median_control_ns", "binding", "passed")


def summarize(directory):
    result = []
    for worker in (1, 2, 3):
        metadata = json.loads((directory / f"worker-{worker}.json").read_text())
        ticks = metadata["clock"]["resolution"] * 1e9
        pairs, outputs, positions = defaultdict(dict), {}, defaultdict(set)
        with (directory / f"worker-{worker}.csv").open() as f:
            for row in csv.DictReader(f):
                key = (row["boundary"], row["group"], row["slice"], int(row["round"]))
                name, pos, elapsed = row["method"], int(row["position"]), int(row["elapsed_ns"])
                assert int(row["worker"]) == worker and name not in pairs[key] and elapsed > 0
                assert pos not in positions[key]
                positions[key].add(pos)
                cell = key[:3]
                assert outputs.setdefault(cell, row["count"]) == row["count"]
                pairs[key][name] = elapsed
        assert len(pairs) == 2 * 3 * 3 * 7
        for boundary, methods in METHODS.items():
            for group in (*GROUPS, "all"):
                groups = GROUPS if group == "all" else [group]
                sample = [pairs[boundary, g, loc, r] for g in groups for loc in SLICES for r in range(7)]
                assert all(set(pair) == methods for pair in sample)
                comparisons = []
                for method in sorted(methods - {"adaptive"}):
                    corrected = median(p[method] - p["adaptive"] for p in sample)
                    ratio = median(p["adaptive"] / p[method] for p in sample)
                    comparisons.append(dict(worker=worker, boundary=boundary, group=group, control=method,
                                            pairs=len(sample), median_ratio=ratio, median_saved_ns=corrected,
                                            median_candidate_ns=median(p["adaptive"] for p in sample),
                                            median_control_ns=median(p[method] for p in sample),
                                            passed=int(ratio < 1 and corrected > 2 * ticks)))
                worst = max(row["median_ratio"] for row in comparisons)
                for row in comparisons:
                    row["binding"] = int(row["median_ratio"] == worst)
                result.extend(comparisons)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    args = p.parse_args()
    rows = summarize(args.directory)
    with (args.directory / "summary.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
