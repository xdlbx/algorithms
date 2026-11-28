"""Verify every frozen date, call count, result and method before aggregating."""
import argparse
import csv
from collections import defaultdict
from fractions import Fraction
import gzip
from itertools import zip_longest
import json
from pathlib import Path
from statistics import median

from design import (CANDIDATE, HERE, MAX_CALLS, MIN_CALLS, MODES, MONTH, TARGET_NS,
                    WORKERS, cases, schedule, scopes)


def read_measurements(path, mode, worker, stage, fixtures):
    reference = cases(fixtures, stage)
    times = defaultdict(lambda: defaultdict(list))
    count = total_calls = 0
    with gzip.open(path, "rt", newline="", encoding="utf-8") as f:
        for position, (event, row) in enumerate(zip_longest(schedule(mode, worker, stage), csv.DictReader(f))):
            if row is None or event is None:
                raise ValueError(f"{path.name}: incomplete or surplus observations")
            batch, date, method = event
            want = reference[date]
            identity = (mode, worker, stage, str(position), str(batch), date, method,
                        want["n"], want["w"], want["sha256"], want["profile"])
            observed = tuple(row[k] for k in ("mode", "worker", "stage", "position", "batch", "date",
                                               "method", "n", "width", "input_sha256", "profile"))
            if observed != identity:
                raise ValueError(f"{path.name}:{position}: incorrect schedule, input or profile")
            calls, elapsed = int(row["calls"]), int(row["elapsed_ns"])
            if not MIN_CALLS <= calls <= MAX_CALLS or elapsed <= 0 or (elapsed < TARGET_NS and calls < MAX_CALLS):
                raise ValueError(f"{path.name}:{position}: invalid timing batch")
            times[date][method].append((Fraction(elapsed, calls), calls, elapsed))
            total_calls += calls
            count += 1
    return times, count, total_calls


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def analyze(raw, fixtures, output):
    stems = {f"{mode}-{worker}-{stage}" for mode in MODES for worker in WORKERS for stage in MONTH}
    if {p.name for p in raw.iterdir() if p.is_file()} != {s + e for s in stems for e in (".json", ".csv.gz")}:
        raise ValueError("The twelve raw files and twelve process receipts must match the registered inventory")
    pairs, summary, workers, decisions = [], [], [], []
    for mode in MODES:
        for worker in WORKERS:
            for stage in MONTH:
                name = f"{mode}-{worker}-{stage}"
                time_by_date, records, calls = read_measurements(raw / (name + ".csv.gz"), mode, worker, stage, fixtures)
                receipt = json.loads((raw / (name + ".json")).read_text())
                if tuple(receipt[k] for k in ("mode","worker","stage")) != (mode,worker,stage):
                    raise ValueError(f"{name}: mislabeled process receipt")
                if (receipt["warmup_jit_traces"] > 0) != (mode == "pypy-jit"):
                    raise ValueError(f"{name}: incorrect runtime trace state")
                if min(receipt[k] for k in ("startup_ns","imports_and_library_ns","synthetic_warmup_ns","input_setup_ns")) <= 0:
                    raise ValueError(f"{name}: invalid process costs")
                workers.append(dict(receipt, raw_rows=records, verified_calls=calls))
                comparisons = defaultdict(list)
                for date, series in sorted(time_by_date.items()):
                    times = {method: sorted(samples)[1] for method, samples in series.items()}
                    candidate = times[CANDIDATE][0]
                    for scope, rivals in scopes(mode).items():
                        best = min(rivals, key=lambda method: (times[method][0], method))
                        control = times[best][0]
                        ratio = candidate / control
                        resolved = all(avg >= 1000 or (n >= 16 and ns >= 20_000)
                                       for avg,n,ns in (times[CANDIDATE],times[best]))
                        pairs.append(dict(mode=mode, worker=worker, stage=stage, scope=scope, date=date,
                                          best=best, ratio_numerator=ratio.numerator, ratio_denominator=ratio.denominator,
                                          ratio=float(ratio), candidate_ns=float(candidate), best_ns=float(control),
                                          resolved=int(resolved)))
                        comparisons[scope].append((ratio,candidate,control,resolved))
                for scope, comparisons_for_scope in comparisons.items():
                    ratios, candidates, controls, resolved = zip(*comparisons_for_scope)
                    mid = median(ratios)
                    wins = sum(v < 1 for v in ratios)
                    passes = len(ratios) == 8 and wins == 8 and mid <= Fraction(9,10) and all(resolved)
                    summary.append(dict(mode=mode, worker=worker, stage=stage, scope=scope, dates=len(ratios),
                                        wins=wins, median_ratio=float(mid), median_candidate_ns=float(median(candidates)),
                                        median_best_ns=float(median(controls)), resolved=sum(resolved), passes=int(passes)))
    if len({r["library_sha256"] for r in workers}) != 1:
        raise ValueError("Native library changed between processes")
    for mode in MODES:
        for scope in scopes(mode):
            subset = [r for r in summary if r["mode"] == mode and r["scope"] == scope]
            decisions.append(dict(mode=mode, scope=scope, wins=sum(r["wins"] for r in subset),
                                  date_worker_pairs=sum(r["dates"] for r in subset),
                                  arms_passing=sum(r["passes"] for r in subset), arms=len(subset),
                                  all_arms_pass=int(len(subset)==4 and all(r["passes"] for r in subset))))
    output.mkdir(parents=True, exist_ok=True)
    for name, rows in (("pairs",pairs),("summary",summary),("decisions",decisions),("processes",workers)):
        write_csv(output / (name + ".csv"), rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=HERE / "raw")
    parser.add_argument("--fixtures", type=Path, default=HERE / "fixtures")
    parser.add_argument("--output", type=Path, default=HERE)
    args = parser.parse_args()
    analyze(args.raw, args.fixtures, args.output)
