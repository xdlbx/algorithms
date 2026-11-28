"""Run paired unsigned-64-bit sorts on the shared fixture manifest."""
import argparse
import csv
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from random import Random
from time import perf_counter_ns

import numpy as np

from support import SLUGS, load


@dataclass(frozen=True)
class Method:
    name: str
    native: bool
    run: object


def numpy_sort(kind):
    def run(data):
        data.sort(kind=kind)
        return "native"
    return run


def histogram_or_radix(data):
    if not len(data):
        return "trivial"
    lo, hi = int(data.min()), int(data.max())
    if hi-lo >= 4*len(data):
        data.sort(kind="stable")
        return "radix_fallback"
    # Subtract in uint64 first; after the cap check the relative values fit
    # np.intp on all fixture sizes, including for original keys above 2^63.
    counts = np.bincount((data - np.uint64(lo)).astype(np.intp))
    distinct = np.flatnonzero(counts)
    data[:] = np.repeat(distinct.astype(np.uint64) + np.uint64(lo), counts[distinct])
    return "histogram"


def round_trip(kernel):
    def run(keys):
        array = np.asarray(keys, dtype=np.uint64)
        route = kernel(array)
        keys[:] = array.tolist()
        return route
    return run


def catalogue():
    methods = [Method(slug, False, load(slug)) for slug in SLUGS]
    def list_sort(keys):
        keys.sort()
        return "native"
    methods.append(Method("python-list-sort", False, list_sort))
    for label, kernel in [("quicksort", numpy_sort("quicksort")),
                          ("heapsort", numpy_sort("heapsort")),
                          ("stable", numpy_sort("stable")),
                          ("bounded-histogram-or-stable", histogram_or_radix)]:
        methods.append(Method(f"numpy-{label}-ndarray-native", True, kernel))
        methods.append(Method(f"numpy-{label}-list-roundtrip", False, round_trip(kernel)))
    return methods


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=Path(__file__).resolve().parent/"fixtures/generated/manifest.csv")
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("timings.csv"))
    args = parser.parse_args()
    with args.manifest.open() as handle:
        rows = list(csv.DictReader(handle))
    rng = Random(0xBEA8F)
    methods = catalogue()
    with args.output.open("w", newline="") as dest:
        writer = csv.writer(dest)
        writer.writerow(("language","family","n","rep","method","elapsed_ns","route","verified","method_order"))
        for rep in sorted({int(r["rep"]) for r in rows}):
            blocks = [r for r in rows if int(r["rep"]) == rep]
            rng.shuffle(blocks)
            for block in blocks:
                raw = (args.manifest.parent/block["path"]).read_bytes()
                n = int(block["n"])
                if len(raw) != 8*n or sha256(raw).hexdigest() != block["sha256"]:
                    raise ValueError(f"bad fixture {block['path']}")
                base = np.frombuffer(raw, dtype="<u8").astype(np.uint64, copy=False)
                source = base.tolist()
                expected = sorted(source)
                expected_array = np.asarray(expected, dtype=np.uint64)
                order = list(methods)
                rng.shuffle(order)
                for pos, method in enumerate(order):
                    data = base.copy() if method.native else source.copy()
                    start = perf_counter_ns()
                    route = method.run(data)
                    elapsed = perf_counter_ns() - start
                    exact = np.array_equal(data, expected_array) if method.native else data == expected
                    if not exact:
                        raise AssertionError(f"{method.name} on {block['path']}")
                    if rep:
                        writer.writerow(("python",block["family"],n,rep,method.name,elapsed,route,"yes",pos))
            dest.flush()


if __name__ == "__main__":
    main()
