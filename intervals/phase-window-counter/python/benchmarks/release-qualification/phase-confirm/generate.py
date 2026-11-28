"""Build fresh Phase Window inputs and a common schedule for the Anchor comparison harness."""

import argparse
import csv
import hashlib
import random
import struct
from pathlib import Path


def make(family, size, repetition):
    rng = random.Random(f"qualification-2026-phase/{family}/{size}/{repetition}")
    w = 65521
    keys = []
    low, high = 0, w - 1
    if family == "wide_gaps":
        start = rng.randrange(w)
        return [start + (w + 2) * i for i in range(size)], w
    for j in range(size // 2):
        base = (6 * j + 2) * w
        left, right = rng.randrange(w // 4), rng.randrange(3 * w // 4, w)
        keys.extend((base + left, base + right))
        low, high = max(low, left + 1), min(high, right)
    return keys, high - low + 1


def main():
    p = argparse.ArgumentParser()
    p.add_argument("destination", type=Path)
    args = p.parse_args()
    out = args.destination
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for rep in range(9):
        block = []
        for n in (8192, 32768):
            for family in ("shared_window", "wide_gaps"):
                keys, expected = make(family, n, rep)
                data = struct.pack(f"<{n}Q", *keys)
                name = f"{family}-{n}-{rep}.u64le"
                (out / name).write_bytes(data)
                methods = [
                    "anchor-mask",
                    "phase-window",
                    "anchor-scalar",
                    "anchor-difference",
                    "endpoint-sweep",
                    "dense-difference",
                    "bitset",
                ]
                random.Random(f"qualification-order/{family}/{n}").shuffle(methods)
                k = rep % len(methods)
                block.append(
                    (
                        family,
                        n,
                        65521,
                        1,
                        rep,
                        name,
                        hashlib.sha256(data).hexdigest(),
                        expected,
                        "|".join(methods[k:] + methods[:k]),
                    )
                )
        random.Random(f"qualification-block/{rep}").shuffle(block)
        rows.extend(block)
    with (out / "schedule.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow("family n w c rep path sha256 expected methods".split())
        writer.writerows(rows)


if __name__ == "__main__":
    main()
