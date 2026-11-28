"""Compare both counters to the fastest applicable competitor on each repetition."""

import csv
from collections import defaultdict
from pathlib import Path
from statistics import median
import sys


def summarize(directory):
    for path in sorted(directory.glob("*.csv")):
        cells = defaultdict(lambda: defaultdict(dict))
        with path.open() as stream:
            for r in csv.DictReader(stream):
                rep = int(r["rep"])
                if rep:
                    cells[r["family"], int(r["n"])][rep][r["method"]] = (
                        int(r["elapsed_ns"]),
                        int(r["calls"]),
                        int(r["result"]),
                    )
        for (family, n), reps in sorted(cells.items()):
            if len(reps) != 8:
                raise ValueError("incomplete panel")
            for candidate in ("anchor-mask", "phase-window"):
                times, fastest, ratios = [], [], []
                batched = True
                for methods in reps.values():
                    assert len({v[2] for v in methods.values()}) == 1
                    elapsed = {k: v[0] / v[1] for k, v in methods.items()}
                    t = elapsed.pop(candidate)
                    k = min(elapsed, key=elapsed.get)
                    batched &= min(methods[candidate][0], methods[k][0]) >= 50000
                    times.append(t)
                    fastest.append(elapsed[k])
                    ratios.append(elapsed[k] / t)
                yield (
                    path.stem,
                    family,
                    n,
                    candidate,
                    len(reps),
                    sum(r > 1 for r in ratios),
                    min(ratios),
                    median(ratios),
                    max(ratios),
                    batched and min(median(times), median(fastest)) >= 1000,
                )


if __name__ == "__main__":
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(
        "language family n candidate pairs wins minimum median maximum resolved".split()
    )
    w.writerows(summarize(Path(sys.argv[1])))
