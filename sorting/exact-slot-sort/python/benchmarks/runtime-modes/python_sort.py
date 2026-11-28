"""Run the public APIs on identical list inputs with full output verification."""

import argparse
import array
import csv
import hashlib
import importlib
from pathlib import Path
import random
import sys
from time import perf_counter_ns


def main():
    ap = argparse.ArgumentParser()
    for key in ("repo", "manifest", "candidate", "std", "output"):
        ap.add_argument(key, type=Path)
    ap.add_argument("--compiled", type=Path)
    a = ap.parse_args()
    bench = a.repo / "sorting/exact-slot-sort/python/benchmarks"
    sys.path.insert(0, str(bench))
    from support import FOLDERS

    methods = {}
    for key, folder in FOLDERS.items():
        directory = a.compiled or a.repo / "sorting" / folder / "python"
        sys.path.insert(0, str(directory.resolve()))
        module = importlib.import_module(folder.replace("-", "_"))
        if a.compiled and Path(module.__file__).suffix not in (".pyd", ".so"):
            raise RuntimeError(f"compiled module missing: {module.__file__}")
        methods[key] = module.sort_in_place
    sys.path.insert(0, str(a.repo / "sorting/mean-width-pair-sort/python"))
    from mean_width_pair_sort_native import NativeMeanWidthPairSort

    methods["public-native"] = NativeMeanWidthPairSort.load(a.candidate).sort_in_place
    methods["same-loader-std-sort"] = NativeMeanWidthPairSort.load(a.std).sort_in_place
    methods["python-list-sort"] = list.sort
    try:
        import numpy
    except ImportError:
        pass
    else:
        import benchmark

        for method in benchmark.catalogue():
            if not method.native and method.name.startswith("numpy-"):
                methods[method.name] = method.run
    rng = random.Random(22031)
    with a.manifest.open() as f, a.output.open("w", newline="") as o:
        w = csv.writer(o, lineterminator="\n")
        w.writerow(
            "language family n rep method elapsed_ns route verified method_order".split()
        )
        inputs = list(csv.DictReader(f))
        for rep in sorted({int(r["rep"]) for r in inputs}):
            blocks = [r for r in inputs if int(r["rep"]) == rep]
            rng.shuffle(blocks)
            for r in blocks:
                raw = (a.manifest.parent / r["path"]).read_bytes()
                assert (
                    hashlib.sha256(raw).hexdigest() == r["sha256"]
                    and len(raw) == int(r["n"]) * 8
                )
                values = array.array("Q")
                values.frombytes(raw)
                if sys.byteorder != "little":
                    values.byteswap()
                values = values.tolist()
                expected = sorted(values)
                order = list(methods)
                rng.shuffle(order)
                for i, name in enumerate(order):
                    buf = values.copy()
                    start = perf_counter_ns()
                    route = methods[name](buf)
                    dt = perf_counter_ns() - start
                    if buf != expected:
                        raise ValueError((name, r["path"]))
                    if rep:
                        w.writerow(
                            (
                                "python",
                                r["family"],
                                r["n"],
                                rep,
                                name,
                                dt,
                                route or "native",
                                "yes",
                                i,
                            )
                        )


if __name__ == "__main__":
    main()
