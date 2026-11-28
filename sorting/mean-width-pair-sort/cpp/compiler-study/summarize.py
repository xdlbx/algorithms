"""Report paired ratios without selecting the quickest method per repetition."""

import csv
from collections import defaultdict
from pathlib import Path
from statistics import median
import sys


def main():
    raw, summary = map(Path, sys.argv[1:])
    groups = defaultdict(lambda: defaultdict(dict))
    context = defaultdict(set)
    with raw.open() as f:
        for r in csv.DictReader(f):
            key = r["profile"], r["family"], int(r["n"])
            rep = int(r["rep"])
            method = r["method"]
            if rep in groups[key][method]:
                raise ValueError("duplicate timing")
            groups[key][method][rep] = int(r["elapsed_ns"])
            if method == "mean-certified":
                context[key].add((r["route"], r["certified_path"]))
    controls_only = any("libdivide" in timings for timings in groups.values())
    if len(groups) != (14 if controls_only else 56):
        raise ValueError("incomplete compiler experiment")
    with summary.open("w", newline="") as out:
        w = csv.writer(out)
        w.writerow(
            (
                "profile",
                "family",
                "n",
                "method",
                "route_and_certificate",
                "median_ns_per_key",
                "median_divide_over_method",
                "min_divide_over_method",
                "max_divide_over_method",
                "faster_than_divide_reps",
                "fastest_established_control",
                "median_control_over_method",
            )
        )
        for key, m in sorted(groups.items()):
            if len(m) != (5 if controls_only else 11) or any(
                set(v) != set(range(1, 9)) for v in m.values()
            ):
                raise ValueError(key)
            ratio = lambda a, b: [m[a][j] / m[b][j] for j in range(1, 9)]
            external = set(m) - {
                "mean-divide",
                "mean-lower",
                "mean-certified",
                "any-spacing",
                "exact-slot",
            }
            control = min(external, key=lambda s: (median(m[s].values()), s))
            for method in sorted(m):
                div = ratio("mean-divide", method)
                paths = "|".join(f"{r}/{p}" for r, p in sorted(context[key]))
                w.writerow(
                    (
                        *key,
                        method,
                        paths,
                        round(median(m[method].values()) / key[2], 6),
                        round(median(div), 6),
                        round(min(div), 6),
                        round(max(div), 6),
                        sum(v > 1 for v in div),
                        control,
                        round(median(ratio(control, method)), 6),
                    )
                )


if __name__ == "__main__":
    main()
