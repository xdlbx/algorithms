"""Use only matched public representations and retain each supported operating mode."""

import csv
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
rows = []
for path in sorted((HERE / "raw").glob("*.csv")):
    domain, mode = path.stem.split("-", 1)
    cells = defaultdict(lambda: defaultdict(dict))
    with path.open() as f:
        for row in csv.DictReader(f):
            if not int(row["rep"]):
                continue
            name = row["method"]
            if name.endswith("-ndarray-native") or name.endswith("-narray-native"):
                continue
            cells[row["family"], int(row["n"])][int(row["rep"])][name] = Fraction(
                int(row["elapsed_ns"]), int(row.get("calls", 1))
            )
    for (family, n), trials in sorted(cells.items()):
        for method in sorted(next(iter(trials.values()))):
            costs = []
            shares = []
            trials_won = 0
            for trial in trials.values():
                t = trial[method]
                rival = min(v for k, v in trial.items() if k != method)
                shares.append(t / rival)
                costs.append(t)
                trials_won += int(t < rival)
            rows.append(
                (
                    domain,
                    mode,
                    family,
                    n,
                    method,
                    len(trials),
                    trials_won,
                    round(float(median(costs)), 3),
                    round(float(100 * (1 - median(shares))), 3),
                )
            )
with (HERE / "summary.csv").open("w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        "domain mode family n method pairs wins median_nanoseconds median_percent_less_time".split()
    )
    w.writerows(rows)
