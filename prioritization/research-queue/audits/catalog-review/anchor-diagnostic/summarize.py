"""Compute the prespecified per-round ratios from the two development workers."""
from collections import Counter, defaultdict
import csv
from fractions import Fraction
from pathlib import Path
from statistics import median

here = Path(__file__).resolve().parent
for seed in (931071, 991429):
    with (here / f"{seed}.csv").open() as f:
        groups = defaultdict(lambda: defaultdict(dict))
        for row in csv.DictReader(f):
            panel = groups[row["month"]][int(row["round"])]
            assert row["method"] not in panel and int(row["elapsed_ns"]) >= 5_000_000
            panel[row["method"]] = Fraction(int(row["elapsed_ns"]), int(row["calls"]))
    assert len(groups) == 2
    for month, rounds in sorted(groups.items()):
        assert set(rounds) == set(range(7)) and all(len(times) == 18 for times in rounds.values())
        for name in ("one", "one-61"):
            ratios, against_original, against_two, leaders = [], [], [], []
            for times in rounds.values():
                best = min((k for k in times if k != name), key=times.get)
                leaders.append(best)
                ratios.append(times[name] / times[best])
                against_original.append(times[name] / times["anchor-mask"])
                against_two.append(times[name] / times["two" if name == "one" else "two-61"])
            print(seed, month[:7], name, "vs fastest", round(float(median(ratios)), 5),
                  "round wins", sum(r < 1 for r in ratios), "/ 7", "vs original",
                  round(float(median(against_original)), 5), "vs matched two-remainder",
                  round(float(median(against_two)), 5), "leaders", dict(Counter(leaders)))
