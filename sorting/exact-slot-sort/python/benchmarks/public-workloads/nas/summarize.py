"""Validate paired timing coverage and summarize full-output C++ calls on NPB keys."""

import argparse
from collections import Counter, defaultdict
import csv
from pathlib import Path
from statistics import median

CANDIDATES = [
    "exact-slot-sort",
    "one-spill-sort",
    "twin-bucket-sort",
    "any-spacing-pair-sort",
    "mean-width-pair-sort",
]
CONTROLS = [
    "std-sort",
    "highway-vqsort",
    "ska-radix",
    "byte-radix",
    "bounded-count",
    "bounded-count32",
]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("results", type=Path)
    a = p.parse_args()
    with (a.results / "timings.csv").open() as f:
        rows = list(csv.DictReader(f))
    sizes, times, routes, orders = (
        {},
        defaultdict(dict),
        defaultdict(Counter),
        defaultdict(set),
    )
    for r in rows:
        cls, method, n = r["class"], r["method"], int(r["n"])
        cell = int(r["iteration"]), int(r["block"])
        if (
            r["full_vector_checked"] != "true"
            or r["official_probes_checked"] != "5"
            or int(r["elapsed_ns"]) <= 0
            or cell in times[cls, method]
            or method not in CANDIDATES + CONTROLS
            or not 1 <= int(r["order"]) <= 11
            or int(r["order"]) in orders[cls, cell]
        ):
            raise ValueError(r)
        if sizes.setdefault(cls, n) != n:
            raise ValueError("inconsistent class size")
        times[cls, method][cell] = int(r["elapsed_ns"])
        routes[cls, method][r["route"]] += 1
        orders[cls, cell].add(int(r["order"]))
    summary = []
    for cls, n in sizes.items():
        block_count = max(b for i, b in times[cls, CONTROLS[0]])
        cells = {(i, b) for i in range(1, 11) for b in range(1, block_count + 1)}
        for m in CANDIDATES + CONTROLS:
            if set(times[cls, m]) != cells:
                raise ValueError((cls, m, "missing cells"))
        baseline = min(CONTROLS, key=lambda m: median(times[cls, m].values()))
        for name in CANDIDATES + CONTROLS:
            matched = [
                times[cls, baseline][cell] / times[cls, name][cell] for cell in cells
            ]
            values = times[cls, name].values()
            summary.append(
                [
                    cls,
                    n,
                    name,
                    len(values),
                    median(values),
                    f"{median(values)/n:.6f}",
                    baseline,
                    f"{median(matched):.6f}",
                    f"{min(matched):.6f}",
                    f"{max(matched):.6f}",
                    sum(x >= 1 / 0.9 for x in matched),
                    "|".join(f"{r}:{c}" for r, c in sorted(routes[cls, name].items())),
                ]
            )
    with (a.results / "summary.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            "class,n,method,timed_calls,median_ns,median_ns_per_key,fastest_control,paired_median_control_over_method,paired_min,paired_max,calls_at_least_10pct_faster,route_counts".split(
                ","
            )
        )
        w.writerows(summary)


if __name__ == "__main__":
    main()
