"""Summarize each paired fixture against its fastest measured competitor."""

import csv
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median

directory = Path(sys.argv[1])
results = []
for path in sorted(directory.glob("*.csv")):
    cells = defaultdict(lambda: defaultdict(dict))
    with path.open() as f:
        for row in csv.DictReader(f):
            rep = int(row["rep"])
            if rep:
                cells[row["family"], int(row["n"])][rep][row["method"]] = int(
                    row["elapsed_ns"]
                ) / int(row["calls"])
    for (family, n), reps in sorted(cells.items()):
        assert len(reps) == 8
        ratios = []
        for methods in reps.values():
            assert len(methods) == 7
            t = methods.pop("phase-window")
            ratios.append(min(methods.values()) / t)
        results.append(
            (
                path.stem,
                family,
                n,
                len(reps),
                sum(r > 1 for r in ratios),
                min(ratios),
                median(ratios),
                max(ratios),
            )
        )
w = csv.writer(sys.stdout, lineterminator="\n")
w.writerow("language family n pairs wins minimum median maximum".split())
w.writerows(results)
