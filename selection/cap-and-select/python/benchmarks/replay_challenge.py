"""Replay the upstream challenge or held-out confirmation from audited timings."""

from collections import Counter, defaultdict
import csv
from pathlib import Path
from statistics import median
import sys

from summarize import CONTROLS, LIMIT

CONTROLS = CONTROLS | {"zstd_full", "zstd_block"}
METHODS = CONTROLS | {"striped", "vector"}


def replay(folder, out):
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(("worker", "day", "n", "spill", "q999", "fastest_control", "striped_ns",
                     "median_ratio", "vs_zstd_full", "vs_zstd_block"))
    passed = True
    for worker in ("A", "B"):
        with (folder / f"{worker}.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        grouped, shared = defaultdict(dict), {}
        for row in rows:
            assert row["worker"] == worker
            day, rnd = int(row["day"]), int(row["round"])
            shape = tuple(int(row[key]) for key in ("n", "tail_count", "q50", "q90", "q99", "q999",
                                                     "fitted_estimated_bytes"))
            assert shape == shared.setdefault(day, shape)
            method = row["method"]
            ms = grouped[day, rnd]
            assert method not in ms and float(row["ns_per_call"]) > 0
            ms[method] = float(row["ns_per_call"])
        assert len(grouped) == 72
        all_ratios, wins = [], 0
        for day in range(1, 9):
            stripes, ratios, full, block, winners = [], [], [], [], Counter()
            for rnd in range(9):
                m = grouped[day, rnd]
                expected = METHODS if shared[day][-1] <= LIMIT else METHODS - {"fitted"}
                assert set(m) == expected
                winner = min(sorted(CONTROLS & expected), key=m.__getitem__)
                winners[winner] += 1
                stripes.append(m["striped"])
                ratios.append(m["striped"] / m[winner])
                full.append(m["striped"] / m["zstd_full"])
                block.append(m["striped"] / m["zstd_block"])
            ratio = median(ratios)
            wins += ratio < 1
            all_ratios.extend(ratios)
            n, spill, _, _, _, q999, _ = shared[day]
            writer.writerow([worker, day, n, spill, q999, winners.most_common(1)[0][0],
                             f"{median(stripes):.2f}", f"{ratio:.8f}",
                             f"{median(full):.8f}", f"{median(block):.8f}"])
        ratio = median(all_ratios)
        gate = ratio <= 0.90 and wins == 8
        passed &= gate
        print(f"worker {worker}: median {ratio:.8f}, wins {wins}/8, gate={gate}", file=sys.stderr)
    return passed


if __name__ == "__main__":
    success = replay(Path(sys.argv[1]), sys.stdout)
    sys.exit(0 if success or "--report-only" in sys.argv[2:] else 1)
