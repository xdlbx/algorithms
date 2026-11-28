"""Replay the two published scout methods on the same six fixed fixture hashes."""

from array import array
import csv
from hashlib import sha256
from pathlib import Path
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "phase-window-counter/python"))
from phase_window_counter import count as previous_count
from unfused import count as scout_count


def main(fixtures, destination):
    with (HERE / "fixtures.csv").open() as stream:
        records = {row["rep"]: row for row in csv.DictReader(stream)}
    methods = {"anchor-mask": scout_count, "phase-window": previous_count}
    batches = {}
    with (HERE / "timings.csv").open() as stream, destination.open(
        "w", newline=""
    ) as output:
        original = csv.DictReader(stream)
        writer = csv.DictWriter(output, original.fieldnames, lineterminator="\n")
        writer.writeheader()
        current = None
        for row in original:
            rep, method = row["rep"], row["method"]
            if rep != current:
                record = records[rep]
                raw = (fixtures / record["path"]).read_bytes()
                assert sha256(raw).hexdigest() == record["sha256"]
                items = array("Q")
                items.frombytes(raw)
                if sys.byteorder != "little":
                    items.byteswap()
                keys = items.tolist()
                current = rep
            fn = methods[method]
            calls = 1 if rep == "0" else batches[method]
            start = perf_counter_ns()
            for _ in range(calls):
                result = fn(keys, 4093, 1)
                if result != 0:
                    raise AssertionError(result)
            elapsed = max(1, perf_counter_ns() - start)
            if rep == "0":
                batches[method] = min(4096, (500000 + elapsed - 1) // elapsed)
            writer.writerow(dict(row, elapsed_ns=elapsed, calls=calls, result=result))


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
