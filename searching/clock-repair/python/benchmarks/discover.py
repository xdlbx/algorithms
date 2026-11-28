"""Frozen NOAA discovery benchmark and exact-output test runner."""

import argparse
from bisect import bisect_right
import calendar
import csv
import gzip
from itertools import combinations_with_replacement, product
from pathlib import Path
import random
import sys
from time import perf_counter_ns

import numpy as np
import pandas as pd
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from clock_repair import asof_indices, checked, native_methods, searchsorted

CANDIDATE = "clock_group"
DIAGNOSTICS = {"clock_point", "vector_clock", CANDIDATE}
CONTROLS = {"merge_point", "merge_group", "numpy", "pandas", "polars", "python"}
ROUNDS = 9
CALLS = 20
DAY = 86_400


def capture(path, year):
    groups = [[] for _ in range(8)]
    with gzip.open(path, "rt", encoding="ascii") as stream:
        for line in stream:
            if not line.strip() or line.startswith("#"):
                continue
            y, month, d, h, m = map(int, line.split()[:5])
            if y == year and 1 <= month <= 8:
                groups[month - 1].append(calendar.timegm((y, month, d, h, m, 0)))
    result = [np.array(group, dtype=np.int64) for group in groups]
    if any(not len(group) or (group[1:] < group[:-1]).any() for group in result):
        raise ValueError(f"empty or unordered fixture in {path}")
    return result


def oracle(observed, queries, tolerance):
    data = observed.tolist()
    output = []
    for q in queries.tolist():
        at = bisect_right(data, q) - 1
        output.append(at if at >= 0 and q - data[at] <= tolerance else -1)
    return np.array(output, dtype=np.int64)


def python_merge(observed, queries, tolerance):
    tolerance = checked(observed, queries, tolerance)
    data = observed.tolist()
    output = []
    at = 0
    for q in queries.tolist():
        while at < len(data) and data[at] <= q:
            at += 1
        output.append(at - 1 if at and q - data[at - 1] <= tolerance else -1)
    return np.array(output, dtype=np.int64)


def pandas_asof(observed, queries, tolerance):
    tolerance = checked(observed, queries, tolerance)
    left = pd.DataFrame({"time": queries}, copy=False)
    right = pd.DataFrame({"time": observed, "row": pd.array(np.arange(observed.size), dtype="Int64")}, copy=False)
    result = pd.merge_asof(left, right, on="time", direction="backward", tolerance=tolerance)
    return result["row"].to_numpy(dtype=np.int64, na_value=-1, copy=True)


def polars_asof(observed, queries, tolerance):
    tolerance = checked(observed, queries, tolerance)
    left = pl.DataFrame({"time": queries}).set_sorted("time")
    right = pl.DataFrame({"time": observed, "row": np.arange(observed.size, dtype=np.int64)}).set_sorted("time")
    result = left.join_asof(right, on="time", strategy="backward", tolerance=tolerance)
    return result["row"].fill_null(-1).to_numpy().copy()


def verified(function, obs, q, tolerance, expected):
    actual = function(obs, q, tolerance)
    if actual.dtype != np.int64 or not np.array_equal(actual, expected):
        raise AssertionError((function.__name__, obs, q, tolerance, actual, expected))


def correctness(native):
    methods = [asof_indices, searchsorted, python_merge, *native.values()]
    samples = [np.array(row, dtype=np.int64) for size in range(5)
               for row in combinations_with_replacement((-1, 0, 1, 3600), size)]
    cases = list(product(samples, samples, (0, 1, 3599, 3600)))
    extremes = np.array([-(2**63), -(2**63), -3, -1, 0, 2**63 - 1], dtype=np.int64)
    queries = np.array([-(2**63), -(2**63) + 1, -12, -3, -2, -1, 0, 1, 2**63 - 2, 2**63 - 1],
                       dtype=np.int64)
    cases.extend((extremes, queries, tol) for tol in (0, 1, 3600, 2**63 - 1))
    rng = np.random.default_rng(683004)
    for size in (1, 17, 513, 15_000, 1_000_000):
        obs = np.cumsum(rng.choice([0, 0, 5, 3599, 3600, 3601, 86400], size=size), dtype=np.int64)
        q = np.sort(rng.integers(-5000, int(obs[-1]) + DAY, size=min(size * 2, 1_000_000)))
        cases.append((obs, q, 3600))
    for obs, q, tolerance in cases:
        expected = oracle(obs, q, tolerance)
        for fn in methods:
            verified(fn, obs, q, tolerance, expected)
    print(f"{len(cases)} cases across {len(methods)} implementations")


def measure(args, native, routes):
    methods = {**native, "vector_clock": asof_indices, "numpy": searchsorted,
               "pandas": pandas_asof, "polars": polars_asof, "python": python_merge}
    fixtures = zip(capture(args.station, 2023), capture(args.wind, 2023))
    if pl.thread_pool_size() != 1:
        raise SystemExit("Set POLARS_MAX_THREADS=1 before starting the worker.")
    rng = random.Random({"A": 190731, "B": 391889}[args.worker])
    with open(args.output, "w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("worker", "month", "round", "method", "observed", "queries",
                         "before", "clock", "neighbor", "binary", "elapsed_ns"))
        for month, (obs, q) in enumerate(fixtures, 1):
            expected = oracle(obs, q, 3600)
            for fn in methods.values():
                verified(fn, obs, q, 3600, expected)
            route_counts = routes(obs, q)
            for round_no in range(ROUNDS):
                order = rng.sample(list(methods), len(methods))
                for name in order:
                    fn = methods[name]
                    start = perf_counter_ns()
                    for _ in range(CALLS):
                        fn(obs, q, 3600)
                    elapsed = (perf_counter_ns() - start) / CALLS
                    writer.writerow((args.worker, month, round_no, name, len(obs), len(q),
                                     *route_counts, elapsed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lib", type=Path, required=True)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--station", type=Path)
    parser.add_argument("--wind", type=Path)
    parser.add_argument("--worker", choices=("A", "B"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    native, routes = native_methods(args.lib.resolve())
    if args.test:
        correctness(native)
    else:
        if not all((args.station, args.wind, args.worker, args.output)):
            parser.error("benchmark requires --station, --wind, --worker and --output")
        measure(args, native, routes)


if __name__ == "__main__":
    main()
