"""Run the upstream challenge without changing the frozen candidate or controls."""

import argparse
import csv
import ctypes as C
from pathlib import Path
import random
from time import perf_counter_ns

import numpy as np

from discover import (
    LIMIT, checked, fitted, full_sort, histogram_bytes, native_methods, partition,
    requested, select_counts, test, verify,
)

SEEDS = {"january": {"A": 681021, "B": 91037}, "july": {"A": 51593, "B": 130091}}


def upstream_methods(path):
    library = C.CDLL(str(path))
    pointer = C.POINTER(C.c_uint32)
    size = C.c_size_t
    methods = {}
    for name in ("zstd_full", "zstd_block"):
        native = getattr(library, f"quantile_{name}")
        native.argtypes = [pointer, size, C.POINTER(size), pointer]
        native.restype = C.c_int

        def run(values, ranks, native=native):
            indices = (size * 4)(*checked(values, ranks))
            out = np.empty(4, dtype=np.uint32)
            if native(values.ctypes.data_as(pointer), values.size, indices, out.ctypes.data_as(pointer)):
                raise RuntimeError("Zstandard adapter failed")
            return out

        methods[name] = run
    return methods


def verify_edges(methods, upstream):
    test(methods)
    values = np.array([0, 254, 255, 255, 256, 65535, 65536, 2**32 - 1], dtype=np.uint32)
    for length in (15, 16, 17, 1499, 1500, 1501, 32767, 32768, 32769, 65537):
        data = np.resize(values, length)
        data.setflags(write=False)
        sorted_values = np.sort(data)
        for ranks in ((length - 1, 0, 0, length // 2), requested(length)):
            for method in upstream.values():
                verify(method, data, ranks, sorted_values[list(ranks)])
    print("Checked 40 additional adapter comparisons across vector and block boundaries")


def measure(args, native):
    methods = {"vector": select_counts, "partition": partition, "sort": full_sort,
               "fitted": fitted, **native}
    rng = random.Random(SEEDS[args.phase][args.worker])
    with args.output.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("worker", "day", "round", "method", "n", "tail_count",
                         "fitted_estimated_bytes", "q50", "q90", "q99", "q999", "ns_per_call"))
        for day in range(1, 9):
            values = np.fromfile(args.arrays / f"{day:02d}.u32", dtype="<u4")
            if 20 * values.size + 65_536 > LIMIT:
                raise ValueError("input exceeds the auxiliary memory limit")
            values.setflags(write=False)
            ranks = requested(values.size)
            expected = full_sort(values, ranks)
            tails = int(np.count_nonzero(values > 255))
            fitted_bytes = histogram_bytes(values)
            names = [name for name in methods if name != "fitted" or fitted_bytes <= LIMIT]
            for name in names:
                verify(methods[name], values, ranks, expected)
            for round_no in range(9):
                for name in rng.sample(names, len(names)):
                    function = methods[name]
                    start = perf_counter_ns()
                    for _ in range(5):
                        function(values, ranks)
                    elapsed = (perf_counter_ns() - start) / 5
                    writer.writerow((args.worker, day, round_no, name, len(values), tails,
                                     fitted_bytes, *expected, elapsed))
            stream.flush()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lib", type=Path, required=True)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--arrays", type=Path)
    parser.add_argument("--phase", choices=SEEDS)
    parser.add_argument("--worker", choices=("A", "B"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    upstream = upstream_methods(args.upstream.resolve())
    methods = {**native_methods(args.lib.resolve()), **upstream}
    if args.test:
        verify_edges(methods, upstream)
    elif args.arrays and args.phase and args.worker and args.output:
        measure(args, methods)
    else:
        parser.error("pass --test or all of --arrays, --phase, --worker and --output")
