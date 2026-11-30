"""Report paired diagnostic ratios by worker and slice on the observed January data."""
import argparse
import csv
from pathlib import Path
from statistics import median

COMPARISONS = [("one_slot", "vector"), ("all_slots", "vector"),
               ("one_slot", "all_slots"), ("encode_only", "raw_adaptive")]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    args = p.parse_args()
    result = []
    for worker in (1, 2):
        schedules = {}
        with (args.directory / f"diagnostic-{worker}.csv").open() as stream:
            for row in csv.DictReader(stream):
                key = (row["slice"], row["group"], int(row["round"]))
                pair = schedules.setdefault(key, {})
                assert int(row["worker"]) == worker and row["method"] not in pair
                pair[row["method"]] = int(row["elapsed_ns"])
        assert len(schedules) == 3 * 3 * 13
        for loc in ("head", "middle", "tail"):
            pairs = [schedules[loc, group, r] for group in ("cash", "mixed", "except_cash")
                     for r in range(13)]
            assert all(len(pair) == 7 and min(pair.values()) > 0 for pair in pairs)
            for method, control in COMPARISONS:
                ratio = median(pair[method] / pair[control] for pair in pairs)
                result.append((worker, loc, method, control, len(pairs), ratio,
                               median(pair[method] for pair in pairs), median(pair[control] for pair in pairs)))
    with (args.directory / "diagnostic-summary.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow("worker slice method control pairs median_ratio median_method_ns median_control_ns".split())
        writer.writerows(result)


if __name__ == "__main__":
    main()
