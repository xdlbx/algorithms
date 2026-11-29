"""Fetch and extract the frozen July hours one at a time."""

import argparse
import csv
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from extract import digest, extract_archive

BASE = "https://dumps.wikimedia.org/other/pageviews/2025/2025-07"


def fetch(output, ledger):
    if output.exists():
        raise ValueError("use a fresh destination for confirmation")
    output.mkdir(parents=True)
    rows = []
    for day in range(1, 9):
        name = f"pageviews-202507{day:02d}-000000.gz"
        target = output / f"{day:02d}.u32"
        with TemporaryDirectory(prefix="quantile-archive-", dir=output.parent) as work:
            archive = Path(work) / name
            subprocess.run(["curl", "-fLsS", "--retry", "3", "--retry-delay", "4",
                            "--max-time", "150", f"{BASE}/{name}", "-o", str(archive)], check=True)
            checksum = digest(archive)
            count = extract_archive(archive, target)
        rows.append((f"2025-07-{day:02d}T00:00:00Z", checksum, count, digest(target)))
        print(f"Verified complete gzip and extracted {count:,} rows for July {day}")
    with ledger.open("w", newline="") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(("hour_utc", "gzip_sha256", "count", "uint32_le_sha256"))
        out.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("array_directory", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    fetch(args.array_directory, args.receipt)
