"""Run one preregistered worker on a hash-pinned public TLC file."""
import time
START = time.perf_counter_ns()
import argparse
import csv
import hashlib
import json
import platform
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path

import duckdb
import numpy
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from dictionary_count import (count_accepted, count_arrow, count_arrow_codes,
                              count_python, count_raw_direct)
IMPORT_NS = time.perf_counter_ns() - START
QUERIES = {"cash": (2,), "mixed": (1, 3, 4), "except_cash": (0, 1, 3, 4, 5, 6)}
DISCOVERY = "c4d59da7bbc8abaeeeb1727947ee93d9891a71acb42854bd80db1571b2030510"


def file_digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parquet", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("worker", type=int, choices=(1, 2, 3))
    args = parser.parse_args()
    if file_digest(args.parquet) != DISCOVERY:
        parser.error("expected the pinned discovery file")
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    conn = duckdb.connect(":memory:", config={"threads": 1})

    def count_sql(column, accepted):
        marks = ",".join(str(value) for value in accepted)
        relation = conn.from_arrow(pa.table({"v": column}))
        return relation.aggregate(f"count(*) FILTER (WHERE v IN ({marks}))").fetchall()[0][0]

    raw = pq.read_table(args.parquet, columns=["payment_type"], use_threads=False).column(0).combine_chunks()
    assert raw.type == pa.int64()
    length = min(65536, len(raw) // 3)
    fixtures = []
    for location, offset in zip(("head", "middle", "tail"), (0, (len(raw) - length) // 2, len(raw) - length)):
        sub = raw.slice(offset, length)
        fixtures.append((location, offset, sub, pc.dictionary_encode(sub),
                         Counter(v.as_py() for v in sub if v.is_valid)))
    common = {"adaptive": count_accepted, "arrow": count_arrow,
              "duckdb": count_sql, "python": count_python}

    rng = random.Random(14561 + args.worker)
    rows, fixtures_out = [], []
    for location, offset, sub, encoded, frequencies in fixtures:
        fixtures_out.append({"location": location, "offset": offset, "length": length,
                             "nulls": sub.null_count, "dictionary": encoded.dictionary.to_pylist(),
                             "frequencies": sorted(frequencies.items())})
        for boundary, column in (("prepared", encoded), ("raw", sub)):
            methods = dict(common)
            if boundary == "prepared":
                methods["arrow_codes"] = count_arrow_codes
                for mode in ("scalar", "vector", "positive"):
                    methods[mode] = lambda col, q, m=mode: count_accepted(col, q, mode=m)
            else:
                methods["direct"] = count_raw_direct
            for group, accepted in QUERIES.items():
                expected = sum(frequencies[v] for v in set(accepted))
                for fn in methods.values():
                    if fn(column, accepted) != expected or fn(column, accepted) != expected:
                        raise RuntimeError(f"oracle mismatch for {fn} in {location}/{group}")
                for iteration in range(7):
                    order = list(methods)
                    rng.shuffle(order)
                    for position, name in enumerate(order):
                        fn = methods[name]
                        begin = time.perf_counter_ns()
                        got = fn(column, accepted)
                        elapsed = time.perf_counter_ns() - begin
                        if got != expected:
                            raise RuntimeError(f"wrong timed output for {name}")
                        rows.append((args.worker, boundary, group, location, iteration, position,
                                     name, expected, elapsed))
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / f"worker-{args.worker}.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow("worker boundary group slice round position method count elapsed_ns".split())
        writer.writerows(rows)
    sources = [Path(__file__), HERE.parent / "dictionary_count.py", HERE.parent / "kernels.c",
               HERE.parent / "kernels.so"]
    metadata = dict(worker=args.worker, platform=platform.platform(), machine=platform.machine(),
                    python=platform.python_version(), pyarrow=pa.__version__, numpy=numpy.__version__,
                    duckdb=duckdb.__version__, import_ns=IMPORT_NS, rows=len(raw),
                    clock=time.get_clock_info("perf_counter").__dict__, fixtures=fixtures_out,
                    file_sha256=DISCOVERY, seed=14561+args.worker, threads=1,
                    compiler=subprocess.check_output(["clang", "--version"], text=True).splitlines()[0],
                    build_flags="-O3 -std=c11 -Wall -Wextra -Werror -fPIC -shared",
                    hashes={p.name: file_digest(p) for p in sources})
    (args.output / f"worker-{args.worker}.json").write_text(json.dumps(metadata, indent=2) + "\n")


if __name__ == "__main__":
    main()
