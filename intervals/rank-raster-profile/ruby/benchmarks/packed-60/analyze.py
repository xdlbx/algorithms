"""Recompute date-matched rankings and transport costs from every raw Ruby call batch."""
import argparse
from collections import defaultdict
from fractions import Fraction
import gzip
import csv
from itertools import zip_longest
import json
from pathlib import Path
from statistics import median

from design import (ENDPOINTS, HERE, INPUTS, KERNELS, MAX_CALLS, MIN_CALLS, MODES,
                    STAGES, TARGET_NS, WORKERS, fixtures, schedule, write)


def check_receipt(path, mode, worker, stage):
    row = json.loads(path.read_text())
    if (row["mode"], row["worker"], row["stage"]) != (mode, worker, stage):
        raise ValueError(f"{path.name}: process identity")
    if (row["yjit"], row["zjit"]) != (mode == "yjit", mode == "zjit"):
        raise ValueError(f"{path.name}: JIT flags")
    if not row["runtime"].startswith("ruby ") or not row["fiddle"]:
        raise ValueError(f"{path.name}: runtime")
    counts = [row[k] for k in ("compiled_iseqs_at_entry", "compiled_iseqs_after_warmup", "compiled_iseqs_at_exit")]
    if min(counts) < 0 or counts[1] < counts[0] or (counts[1] > 0) != (mode != "interpreter"):
        raise ValueError(f"{path.name}: compiled instruction sequences")
    costs = ("startup_wall_ns", "imports_and_library_ns", "synthetic_warmup_ns", "fixture_setup_ns", "clock_resolution_ns")
    if min(row[k] for k in costs) <= 0:
        raise ValueError(f"{path.name}: incomplete timing metadata")
    for k in ("library_sha256", "extension_sha256"):
        if len(row[k]) != 64 or any(c not in "0123456789abcdef" for c in row[k]):
            raise ValueError(f"{path.name}: binary digest")
    return row


def measurements(path, mode, worker, stage, cases, resolution):
    samples = defaultdict(list)
    count = total_calls = 0
    with gzip.open(path, "rt", newline="", encoding="utf-8") as f:
        for i, (planned, row) in enumerate(zip_longest(schedule(mode, worker, stage), csv.DictReader(f))):
            if planned is None or row is None:
                raise ValueError(f"{path.name}: missing or extra row")
            round_, date, rep, method = planned
            ref = cases[date]
            expected = (mode, worker, stage, str(i), str(round_), date, rep, method, ref["n"], ref["w"], ref["sha256"], ref["profile"])
            fields = ("mode","worker","stage","position","round","date","representation","method","n","width","input_sha256","profile")
            if tuple(row[k] for k in fields) != expected:
                raise ValueError(f"{path.name}:{i}: schedule, input or output mismatch")
            calls, elapsed = int(row["calls"]), int(row["elapsed_ns"])
            if not MIN_CALLS <= calls <= MAX_CALLS or elapsed <= 0 or (elapsed < TARGET_NS and calls < MAX_CALLS):
                raise ValueError(f"{path.name}:{i}: invalid batch")
            sufficient = elapsed >= max(TARGET_NS, 100 * resolution)
            samples[date, rep, method].append((Fraction(elapsed, calls), sufficient))
            count += 1
            total_calls += calls
    return {k: (median(t for t, _ in v), all(ok for _, ok in v)) for k,v in samples.items()}, count, total_calls


def comparison(key, left, right):
    a, resolved_a = left
    b, resolved_b = right
    ratio = a / b
    return dict(key, numerator=ratio.numerator, denominator=ratio.denominator, ratio=float(ratio),
                candidate_ns=float(a), best_ns=float(b), resolved=int(resolved_a and resolved_b))


def fraction(row):
    return Fraction(row["numerator"], row["denominator"])


def group(rows):
    ratios = [fraction(r) for r in rows]
    mid = median(ratios)
    wins = sum(q < 1 for q in ratios)
    ties = sum(q == 1 for q in ratios)
    resolved = sum(r["resolved"] for r in rows)
    return dict(dates=len(rows), wins=wins, ties=ties, losses=len(rows)-wins-ties, resolved=resolved,
                min_ratio=float(min(ratios)), median_ratio=float(mid), max_ratio=float(max(ratios)),
                median_candidate_ns=median(r["candidate_ns"] for r in rows),
                median_best_ns=median(r["best_ns"] for r in rows),
                passes=int(len(rows) == resolved == wins == 8 and mid <= Fraction(9, 10)))


def analyze(raw, fixture_dir, out):
    names = {f"{m}-{w}-{s}{ext}" for m in MODES for w in WORKERS for s in STAGES for ext in (".csv.gz", ".json")}
    if {p.name for p in raw.iterdir() if p.is_file()} != names:
        raise ValueError("Incomplete or unexpected raw inventory")
    pairs, summaries, processes, boundaries, conversions = [], [], [], [], []
    for mode in MODES:
        for worker in WORKERS:
            for stage in STAGES:
                name = f"{mode}-{worker}-{stage}"
                receipt = check_receipt(raw / (name + ".json"), mode, worker, stage)
                cases = fixtures(fixture_dir, stage)
                t, n, calls = measurements(raw / (name + ".csv.gz"), mode, worker, stage, cases, receipt["clock_resolution_ns"])
                processes.append(dict(receipt, batches=n, verified_calls=calls))
                arm = dict(mode=mode, worker=worker, stage=stage)
                for rep in INPUTS:
                    for endpoint, (candidate, pool) in ENDPOINTS.items():
                        key = dict(arm, representation=rep, endpoint=endpoint)
                        group_rows = []
                        for date in sorted(cases):
                            best = min(pool, key=lambda method: (t[date,rep,method][0], method))
                            row = comparison(dict(key,date=date,candidate=candidate,best=best),
                                             t[date,rep,candidate], t[date,rep,best])
                            group_rows.append(row)
                        pairs.extend(group_rows)
                        summaries.append(dict(key, **group(group_rows)))
                    for kernel in KERNELS:
                        for date in sorted(cases):
                            key = dict(arm, representation=rep, date=date, kernel=kernel)
                            boundaries.append(comparison(key, t[date,rep,"ext-"+kernel], t[date,rep,"fiddle-"+kernel]))
                for method in ("ext-rank", "fiddle-rank", "pure-rank"):
                    for date in sorted(cases):
                        key = dict(arm, date=date, method=method)
                        conversions.append(comparison(key, t[date,"ordinary",method], t[date,"packed",method]))
    for field in ("library_sha256", "extension_sha256", "machine", "system_version", "fiddle"):
        if len({p[field] for p in processes}) != 1:
            raise ValueError(f"Workers disagree about {field}")
    decisions = []
    for mode in MODES:
        for rep in INPUTS:
            for endpoint in ENDPOINTS:
                rows = [r for r in summaries if (r["mode"], r["representation"], r["endpoint"]) == (mode, rep, endpoint)]
                decisions.append(dict(mode=mode, representation=rep, endpoint=endpoint,
                                      primary=int((mode, rep, endpoint) == ("yjit", "packed", "extension-independent")),
                                      **{k:sum(r[k] for r in rows) for k in ("dates","wins","ties","losses","resolved")},
                                      min_arm_median=min(r["median_ratio"] for r in rows), max_arm_median=max(r["median_ratio"] for r in rows),
                                      passing_arms=sum(r["passes"] for r in rows), arms=len(rows)))
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in (("pairs",pairs), ("summary",summaries), ("decisions",decisions),
                       ("boundaries",boundaries), ("representations",conversions), ("processes",processes)):
        write(out / (name + ".csv"), rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=HERE / "raw")
    parser.add_argument("--fixtures", type=Path, default=HERE / "fixtures")
    parser.add_argument("--out", type=Path, default=HERE)
    args = parser.parse_args()
    analyze(args.raw, args.fixtures, args.out)
