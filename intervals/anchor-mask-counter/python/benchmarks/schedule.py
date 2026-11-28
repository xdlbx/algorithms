"""Construct the common workload order with a cyclic rotation for each cell."""

import argparse
import csv
import hashlib
import random
from pathlib import Path


def rng(key):
    return random.Random(int.from_bytes(hashlib.sha256(key.encode()).digest(), "big"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    with (args.directory / "manifest.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    columns = list(rows[0])[:8] + ["methods"]
    with (args.directory / "schedule.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, columns, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for rep in range(6):
            blocks = [row for row in rows if int(row["rep"]) == rep]
            rng(f"anchor-fixture-order/{rep}").shuffle(blocks)
            for row in blocks:
                w, n, c = (int(row[key]) for key in ("w", "n", "c"))
                methods = [
                    "anchor-mask",
                    "phase-window",
                    "anchor-scalar",
                    "anchor-difference",
                    "endpoint-sweep",
                ]
                if w <= 65536:
                    methods.append("dense-difference")
                    if w * max(1, n - c) <= 2**31:
                        methods.append("bitset")
                if n * w <= 2_000_000:
                    methods.append("direct")
                rng(f"anchor-method-order/{row['family']}/{n}").shuffle(methods)
                shift = rep % len(methods)
                row["methods"] = "|".join(methods[shift:] + methods[:shift])
                writer.writerow(row)


if __name__ == "__main__":
    main()
