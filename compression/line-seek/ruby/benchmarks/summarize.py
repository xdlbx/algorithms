"""Recompute the preregistered Line Seek discovery decision from raw paired timings."""

import csv
from pathlib import Path
from statistics import median
import sys


def summarize(directory):
    output = []
    for worker in ("A", "B"):
        with (directory / f"{worker}.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == 8 * 9 * 25 and {row["worker"] for row in rows} == {worker}
        worker_ratios = []
        passes = []
        for fixture in range(8):
            group = [row for row in rows if int(row["fixture"]) == fixture]
            ratios = []
            controls = {}
            ablations = {"line-no-index": [], "fixed-rows-index": []}
            keys = None
            for round_number in range(9):
                round_rows = [row for row in group if int(row["round"]) == round_number]
                samples = {row["method"]: row for row in round_rows}
                assert len(round_rows) == len(samples) == 25
                if keys is None:
                    keys = {name: (row["archive_bytes"], row["single_frame_bytes"], row["eligible"])
                            for name, row in samples.items()}
                else:
                    assert keys == {name: (row["archive_bytes"], row["single_frame_bytes"], row["eligible"])
                                    for name, row in samples.items()}
                candidate = samples["line-seek"]
                candidate_ns = float(candidate["batch_ns"])
                for name, series in ablations.items():
                    series.append(candidate_ns / float(samples[name]["batch_ns"]))
                for name, row in samples.items():
                    assert row["eligible"] == str(int(int(row["archive_bytes"]) * 10 <= int(row["single_frame_bytes"]) * 11))
                    assert float(row["batch_ns"]) > 0
                    if name in ablations or name == "line-seek" or row["eligible"] != "1":
                        continue
                    controls.setdefault(name, []).append(float(row["batch_ns"]))
                available = [series[-1] for series in controls.values() if len(series) == round_number + 1]
                if available:
                    ratios.append(candidate_ns / min(available))
            complete = len(ratios) == 9
            ratio = median(ratios) if complete else None
            passed = candidate["eligible"] == "1" and complete and ratio < 1
            passes.append(passed)
            worker_ratios.extend(ratios)
            fastest = min(controls, key=lambda name: median(controls[name]), default="")
            output.append([worker, fixture, fastest, len(controls), ratio, candidate["archive_bytes"],
                           candidate["single_frame_bytes"], candidate["eligible"],
                           median(ablations["line-no-index"]), median(ablations["fixed-rows-index"]), passed])
        overall = median(worker_ratios) if len(worker_ratios) == 72 else None
        print(f"{worker}: median paired ratio {overall}, {sum(passes)}/8 fixtures passed, "
              f"worker passed: {all(passes) and overall is not None and overall <= 0.90}", file=sys.stderr)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["worker", "fixture", "fastest_control_by_median", "eligible_controls",
                     "median_paired_ratio", "candidate_bytes", "single_frame_bytes", "candidate_eligible",
                     "candidate_over_no_index", "candidate_over_fixed_rows", "fixture_pass"])
    for row in output:
        writer.writerow([f"{value:.6f}" if isinstance(value, float) else value for value in row])


if __name__ == "__main__":
    summarize(Path(sys.argv[1]))
