"""Validate raw samples and replay the Cap and Select discovery gate."""

from collections import Counter, defaultdict
import csv
from itertools import product
from pathlib import Path
from statistics import median
import sys

CONTROLS = {"fitted", "nth", "partition", "radix", "scalar", "sort"}
METHODS = CONTROLS | {"striped", "vector"}
LIMIT = 128 * 1024 * 1024


def replay(folder, output):
    result = csv.writer(output, lineterminator="\n")
    result.writerow(["worker", "day", "n", "spill", "rank50", "rank90", "rank99", "rank999",
                     "fastest_control", "striped_ns", "median_ratio", "ratio_vs_scalar"])
    expected = set(product(range(1, 9), range(9)))
    shared = {}
    for worker in ("A", "B"):
        with (folder / f"{worker}.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        assert {r["worker"] for r in rows} == {worker}
        by_round = defaultdict(dict)
        for row in rows:
            day, round_no = int(row["day"]), int(row["round"])
            method = row["method"]
            fields = tuple(int(row[k]) for k in ("n", "tail_count", "q50", "q90", "q99", "q999",
                                                  "fitted_estimated_bytes"))
            assert fields == shared.setdefault(day, fields)
            elapsed = float(row["ns_per_call"])
            assert method not in by_round[day, round_no] and elapsed > 0
            by_round[day, round_no][method] = elapsed
        assert set(by_round) == expected
        all_ratios, wins = [], 0
        for day in range(1, 9):
            ratios, stripes, ablation, winners = [], [], [], Counter()
            for round_no in range(9):
                methods = by_round[day, round_no]
                eligible = METHODS if shared[day][-1] <= LIMIT else METHODS - {"fitted"}
                assert set(methods) == eligible
                best = min(sorted(eligible & CONTROLS), key=methods.__getitem__)
                winners[best] += 1
                stripes.append(methods["striped"])
                ratios.append(methods["striped"] / methods[best])
                ablation.append(methods["striped"] / methods["scalar"])
            group = median(ratios)
            wins += group < 1
            all_ratios.extend(ratios)
            result.writerow([worker, day, *shared[day][:-1], winners.most_common(1)[0][0],
                             f"{median(stripes):.2f}", f"{group:.8f}", f"{median(ablation):.8f}"])
        ratio = median(all_ratios)
        print(f"{worker}: median ratio {ratio:.8f}, {wins}/8 fixtures faster, "
              f"screen_pass={ratio <= .90 and wins == 8}", file=sys.stderr)


if __name__ == "__main__":
    replay(Path(sys.argv[1]), sys.stdout)
