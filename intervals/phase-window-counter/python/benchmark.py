"""Measure scalar counts on the common sorted uint64 phase fixtures."""
from array import array
import csv
from hashlib import sha256
from pathlib import Path
from random import Random
import sys
from time import perf_counter_ns
from baselines import bitset, dense_difference, direct, event_sweep
from counter import count

HERE = Path(__file__).resolve().parent


def catalogue(n, w, c):
    methods = [("phase-window-counter", count), ("full-event-sweep", event_sweep)]
    if w <= 262144:
        methods.append(("dense-difference", dense_difference))
    if w <= 262144 and w*max(1,n-c) <= 1 << 31:
        methods.append(("integer-bitset", bitset))
    if w <= 16384 and w*max(1,n) <= 4000000:
        methods.append(("direct-binning", direct))
    return methods


def main(manifest, output):
    with manifest.open() as handle:
        rows = list(csv.DictReader(handle))
    rng = Random(75112)
    with output.open("w", newline="") as dest:
        out = csv.writer(dest)
        out.writerow(("language","family","n","w","c","rep","method","elapsed_ns","route","verified","method_order","result"))
        for rep in sorted({int(r["rep"]) for r in rows}):
            blocks = [r for r in rows if int(r["rep"]) == rep]
            rng.shuffle(blocks)
            for row in blocks:
                n,w,c = (int(row[k]) for k in ("n","w","c"))
                raw = (manifest.parent/row["path"]).read_bytes()
                if len(raw) != 8*n or sha256(raw).hexdigest() != row["sha256"]:
                    raise ValueError(f"bad fixture {row['path']}")
                base = array("Q")
                base.frombytes(raw)
                if sys.byteorder != "little":
                    base.byteswap()
                keys = base.tolist()
                if any(keys[i] > keys[i+1] for i in range(n-1)):
                    raise ValueError("keys out of order")
                expected = event_sweep(keys,w,c)
                methods = catalogue(n,w,c)
                rng.shuffle(methods)
                for pos,(name,fn) in enumerate(methods):
                    start = perf_counter_ns()
                    result = fn(keys,w,c)
                    elapsed = perf_counter_ns()-start
                    if result != expected:
                        raise AssertionError(f"{name} on {row['path']}: {result} != {expected}")
                    if rep:
                        out.writerow(("python",row["family"],n,w,c,rep,name,elapsed,"count","yes",pos,result))
            dest.flush()


if __name__ == "__main__":
    manifest = Path(sys.argv[1]) if len(sys.argv)>1 else HERE/"benchmarks/fixtures/generated/manifest.csv"
    output = Path(sys.argv[2]) if len(sys.argv)>2 else HERE/"timings.csv"
    main(manifest, output)
