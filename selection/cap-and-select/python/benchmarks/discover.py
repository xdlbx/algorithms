"""Benchmark four exact ranks and differentially test every implementation."""

import argparse
import csv
from itertools import combinations_with_replacement
from pathlib import Path
import random
import sys
from time import perf_counter_ns

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cap_and_select import checked, native_methods, select_counts

LIMIT = 128 * 1024 * 1024
FRACTIONS = ((1, 2), (9, 10), (99, 100), (999, 1000))


def requested(size):
    return tuple(a * (size - 1) // b for a, b in FRACTIONS)


def full_sort(values, ranks):
    return np.sort(values)[list(checked(values, ranks))]


def partition(values, ranks):
    ranks = checked(values, ranks)
    return np.partition(values, ranks)[list(ranks)]


def histogram_bytes(values):
    # bincount needs an intp input. Its result and cumsum coexist during the scan.
    return max(8 * values.size + 8 * (1 + int(values.max())), 16 * (1 + int(values.max())))


def fitted(values, ranks):
    ranks = checked(values, ranks)
    cumulative = np.bincount(values).cumsum()
    return np.searchsorted(cumulative, ranks, side="right").astype(np.uint32)


def verify(method, values, ranks, expected):
    actual = method(values, ranks)
    if actual.dtype != np.uint32 or not np.array_equal(actual, expected):
        raise AssertionError((method.__name__, ranks, list(actual), list(expected)))


def test(native):
    rng = np.random.default_rng(77203)
    methods = {"vector": select_counts, "partition": partition, "sort": full_sort, **native}
    fixtures = [np.array(row, dtype=np.uint32) for size in range(1, 6)
                for row in combinations_with_replacement((0, 1, 255, 256, 257, 2**32 - 1), size)]
    fixtures += [rng.integers(0, limit, size, dtype=np.uint32)
                 for size in (1, 17, 513, 10_000, 1_000_000)
                 for limit in (9, 257, 2**32)]
    for idx, values in enumerate(fixtures):
        if idx % 2:
            values = values[::-1].copy()
        values.setflags(write=False)
        ordered = np.sort(values)
        ranks_list = [requested(values.size), (values.size - 1, 0, 0, values.size // 2)]
        for ranks in ranks_list:
            for fn in methods.values():
                verify(fn, values, ranks, ordered[list(ranks)])
        for fn in methods.values():
            for bad in ((-1, 0, 0, 0), (values.size, 0, 0, 0), (0,)):
                try:
                    fn(values, bad)
                except ValueError:
                    continue
                raise AssertionError("invalid rank was accepted")
    for fn in methods.values():
        try:
            fn(np.empty(0, dtype=np.uint32), (0, 0, 0, 0))
        except ValueError:
            continue
        raise AssertionError("empty input was accepted")
    print(f"{len(fixtures)*2} valid fixtures across {len(methods)} implementations")


def run(args, native):
    randomizer = random.Random({"A": 48109, "B": 95113}[args.worker])
    methods = {"vector": select_counts, "partition": partition, "sort": full_sort, "fitted": fitted, **native}
    with args.output.open("w", newline="") as stream:
        csv_file = csv.writer(stream, lineterminator="\n")
        csv_file.writerow(("worker", "day", "round", "method", "n", "tail_count", "fitted_estimated_bytes",
                           "q50", "q90", "q99", "q999", "ns_per_call"))
        for day in range(1, 9):
            values = np.fromfile(args.arrays / f"{day:02d}.u32", dtype="<u4")
            values.setflags(write=False)
            ranks = requested(values.size)
            expected = full_sort(values, ranks)
            tail_count = int(np.count_nonzero(values > 255))
            estimated = histogram_bytes(values)
            # Bound transient arrays in the vector and comparison methods before timing.
            if 20 * values.size + 65_536 > LIMIT:
                raise ValueError("array exceeds the preregistered scratch bound")
            names = [name for name in methods if name != "fitted" or estimated <= LIMIT]
            for name in names:
                verify(methods[name], values, ranks, expected)
            for round_no in range(9):
                for name in randomizer.sample(names, len(names)):
                    method = methods[name]
                    before = perf_counter_ns()
                    for _ in range(5):
                        method(values, ranks)
                    ns = (perf_counter_ns() - before) / 5
                    csv_file.writerow((args.worker, day, round_no, name, values.size, tail_count,
                                       estimated, *expected, ns))
            stream.flush()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lib", type=Path, required=True)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--arrays", type=Path)
    parser.add_argument("--worker", choices=("A", "B"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    native = native_methods(args.lib.resolve())
    if args.test:
        test(native)
    elif args.arrays and args.worker and args.output:
        run(args, native)
    else:
        parser.error("need --test or all of --arrays, --worker and --output")
