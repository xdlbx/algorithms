"""Time the reference Python implementations on the shared checksummed schedule."""
from array import array
import csv
from hashlib import sha256
from pathlib import Path
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[2] / "phase-window-counter/python")]
from anchor_mask_counter import count as anchor_count
from phase_window_counter import count as phase_count
from projected import count as projected_count, dispatch
from baselines import event_sweep, dense_difference, bitset, direct


def scalar(keys, w, c):
    return dispatch(keys, w, c, scalar_anchored)


def scalar_anchored(keys, w, c, anchor, length):
    limit = len(keys) - c
    valid = 0
    for j in range(length):
        phase = (anchor + j) % w
        for i in range(limit):
            x = keys[i]
            gap = keys[i+c] - x
            if gap >= w:
                continue
            r = x % w
            distance = phase-r if phase > r else w-(r-phase)
            if distance > gap:
                break
        else:
            valid += 1
    return valid


METHODS = {"anchor-mask": anchor_count, "phase-window": phase_count, "anchor-scalar": scalar,
           "anchor-difference": projected_count,
           "endpoint-sweep": event_sweep, "dense-difference": dense_difference,
           "bitset": bitset, "direct": direct}
HEADER = ("language","family","n","w","c","rep","method","order","elapsed_ns","calls","result")


def main(directory, output):
    batches = {}
    with (directory / "schedule.csv").open() as inp, output.open("w", newline="") as out:
        results = csv.writer(out, lineterminator="\n")
        results.writerow(HEADER)
        for row in csv.DictReader(inp):
            n,w,c,rep,expected = (int(row[k]) for k in ("n","w","c","rep","expected"))
            raw = (directory / row["path"]).read_bytes()
            if sha256(raw).hexdigest() != row["sha256"]:
                raise ValueError(row["path"])
            data = array("Q")
            data.frombytes(raw)
            if sys.byteorder != "little":
                data.byteswap()
            keys = data.tolist()
            if len(keys) != n:
                raise ValueError("invalid input length")
            for order, method in enumerate(row["methods"].split("|")):
                key = row["family"], n, method
                fn = METHODS[method]
                chunk = 1 if rep == 0 else batches[key]
                elapsed = calls = 0
                while True:
                    start = perf_counter_ns()
                    for _ in range(chunk):
                        result = fn(keys, w, c)
                        if result != expected:
                            raise AssertionError((row, method, result))
                    elapsed += max(1, perf_counter_ns()-start)
                    calls += chunk
                    if rep == 0 or elapsed >= 250000 or calls == 4096:
                        break
                    chunk = min(4096-calls, ((500000-elapsed)*calls+elapsed-1)//elapsed)
                if rep == 0:
                    batches[key] = min(4096, (500000 + elapsed-1)//elapsed)
                results.writerow(("Python", row["family"], n,w,c,rep,method,order,elapsed,calls,result))
            out.flush()


if __name__ == "__main__":
    main(*(Path(p) for p in sys.argv[1:]))
