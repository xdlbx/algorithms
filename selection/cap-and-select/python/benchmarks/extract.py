"""Verify and extract the eight pinned January Wikimedia fixtures."""

import argparse
from array import array
import csv
import gzip
from hashlib import sha256
from pathlib import Path
import sys


def digest(path):
    h = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def extract_archive(archive, output):
    values = array("I")
    if values.itemsize != 4:
        raise RuntimeError("requires a platform with 32-bit unsigned int")
    with gzip.open(archive, "rb") as stream:
        for row in stream:
            if row.startswith(b"en "):
                parts = row.rstrip(b"\n").split(b" ")
                if len(parts) != 4 or not parts[2].isdigit():
                    raise ValueError(f"invalid pageview row in {archive.name}")
                values.append(int(parts[2]))
    if not values:
        raise ValueError(f"no desktop en rows in {archive.name}")
    if sys.byteorder != "little":
        values.byteswap()
    with output.open("wb") as stream:
        values.tofile(stream)
    return len(values)


def extract(source, output, receipt):
    rows = []
    output.mkdir(parents=True, exist_ok=True)
    for day in range(1, 9):
        archive = source / f"{day:02d}.gz"
        checksum = digest(archive)
        path = output / f"{day:02d}.u32"
        count = extract_archive(archive, path)
        rows.append((f"2025-01-{day:02d}T00:00:00Z", checksum, count, digest(path)))
    with receipt.open("w", newline="") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(("hour_utc", "gzip_sha256", "count", "uint32_le_sha256"))
        out.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive_directory", type=Path)
    parser.add_argument("output_directory", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    extract(args.archive_directory, args.output_directory, args.receipt)
