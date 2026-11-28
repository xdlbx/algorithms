"""Time one independent warmed Python worker; inputs and answers are pinned."""
import argparse
import csv
import hashlib
import importlib.util
from pathlib import Path
import random
import struct
import time

from controls import methods

def encode(pairs):
    return "|".join(f"{k}:{v}" for k, v in pairs)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fixtures", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("worker", type=int)
    p.add_argument("--mode", default="cpython")
    p.add_argument("--shortrun", action="store_true", help="runtime diagnostic on first subject per arm")
    args = p.parse_args()
    if args.mode == "cython":
        import peak_pair_profile
        if str(peak_pair_profile.__file__).endswith(".py"):
            raise RuntimeError("compiled source was not loaded")
    def rows(name):
        with (args.fixtures / name).open(newline="") as f:
            return list(csv.DictReader(f))
    key = lambda r: (r["source"], r["stage"], r["id"], r["w"])
    answers = {key(r): r["profile"] for r in rows("answers.csv")}
    rng = random.Random(94210 + args.worker)
    queries = rows("manifest.csv")
    if args.shortrun:
        first = {}
        for r in queries:
            first.setdefault((r["source"], r["stage"]), r["id"])
        queries = [r for r in queries if r["id"] == first[(r["source"], r["stage"])]]
    rng.shuffle(queries)
    numpy = importlib.util.find_spec("numpy") is not None
    if numpy:
        import numpy as np
    header = "mode worker source stage id n w sha256 method batch elapsed_ns calls profile".split()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="") as out:
        log = csv.writer(out)
        log.writerow(header)
        for row in queries:
            raw = (args.fixtures/row["path"]).read_bytes()
            assert hashlib.sha256(raw).hexdigest() == row["sha256"]
            xs = list(struct.unpack(f"<{row['n']}Q", raw))
            w = int(row["w"])
            opts = methods(w, numpy)
            order = list(opts)
            rng.shuffle(order)
            expect = answers[key(row)]
            prefix = [args.mode,args.worker,*[row[k] for k in "source stage id n w sha256".split()]]
            for method in order:
                f = opts[method]
                tick = time.perf_counter_ns()
                assert encode(f(xs, w)) == expect, (method, key(row))
                estimate = max(1, time.perf_counter_ns()-tick)
                calls = min(32,max(1,(1_000_000 + estimate - 1)//estimate))
                for batch in range(3):
                    start = time.perf_counter_ns()
                    for _ in range(calls):
                        result = f(xs,w)
                    elapsed = time.perf_counter_ns()-start
                    result = encode(result)
                    assert result == expect, (method, key(row))
                    log.writerow(prefix+[method,batch,elapsed,calls,result])
            out.flush()

if __name__ == "__main__":
    main()
