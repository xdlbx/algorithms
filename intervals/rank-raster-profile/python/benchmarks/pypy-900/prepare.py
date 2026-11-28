"""Unpack or regenerate the fixed March/September 2019 yellow taxi fixtures."""
import argparse
import csv
from datetime import date
import gzip
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures"
CORPUS = HERE.parent / "corpus"
DAYS = (2, 5, 8, 11, 14, 17, 20, 23)
MONTHS = (("discovery", 3), ("confirmation", 9))
N = 32768
W = 900
MANIFEST_FIELDS = "source stage id n w path sha256".split()
AVAILABILITY_FIELDS = ("source stage id planned_n available_n n status first_second "
                       "last_second ties_at_last_second_selected ties_at_last_second_available").split()


def read_rows(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_rows(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def same_file(actual, expected):
    if actual.read_bytes() != expected.read_bytes():
        raise ValueError(f"{actual} differs from pinned {expected.name}")


def source_file(cache, pin, offline):
    path = cache / pin["name"]

    def check(data):
        with data.open("rb") as f:
            h = sha256()
            for block in iter(lambda: f.read(1024 * 1024), b""):
                h.update(block)
        if h.hexdigest() != pin["sha256"] or data.stat().st_size != int(pin["bytes"]):
            raise ValueError(f"size or SHA-256 mismatch for {pin['name']}")

    if path.exists():
        check(path)
    else:
        if offline:
            raise FileNotFoundError(path)
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            download = Path(tmp) / "download"
            with urlopen(pin["url"]) as response, download.open("wb") as dest:
                shutil.copyfileobj(response, dest)
            check(download)
            download.replace(path)
    return path


def make_keys(cache, output, offline):
    """Use the full sorted daily sample, and count all ties at the cutoff."""
    import numpy as np
    import pyarrow as pa
    import pyarrow.parquet as pq

    pins = {row["name"]: row for row in read_rows(FIXTURES / "sources.csv")}
    manifest, availability = [], []
    for stage, month in MONTHS:
        filename = f"yellow_tripdata_2019-{month:02d}.parquet"
        parquet = pq.ParquetFile(source_file(cache, pins[filename], offline))
        days = [date(2019, month, d) for d in DAYS]
        starts = {d: (d - date(1970, 1, 1)).days * 86400 for d in days}
        samples = {d: [] for d in days}
        for batch in parquet.iter_batches(columns=["tpep_pickup_datetime"], batch_size=131072):
            col = batch.column(0).drop_null()
            if not pa.types.is_timestamp(col.type) or col.type.tz is not None:
                raise ValueError("expected timezone-free civil timestamps")
            divisor = {"s": 1, "ms": 1000, "us": 10**6, "ns": 10**9}[col.type.unit]
            ticks = col.cast(pa.int64()).to_numpy()
            seconds = ticks // divisor
            for d, midnight in starts.items():
                eligible = (seconds >= midnight + 7 * 3600) & (seconds < midnight + 86400)
                if np.any(eligible):
                    if np.any(ticks[eligible] % divisor):
                        raise ValueError(f"subsecond pickup on {d}")
                    samples[d].append(seconds[eligible])
        for d in days:
            ordered = np.sort(np.concatenate(samples[d])) if samples[d] else np.empty(0, np.int64)
            if len(ordered) < N:
                raise ValueError(f"{d} has only {len(ordered)} eligible pickups")
            keys = ordered[:N]
            raw = keys.astype("<u8", copy=False).tobytes()
            rel = f"keys/taxi-{d}.u64le"
            (output / rel).write_bytes(raw)
            common = dict(source="taxi", stage=stage, id=d.isoformat(), n=N)
            manifest.append(dict(common, w=W, path=rel, sha256=sha256(raw).hexdigest()))
            availability.append(dict(common, planned_n=N, available_n=len(ordered), status="complete",
                                     first_second=int(keys[0]), last_second=int(keys[-1]),
                                     ties_at_last_second_selected=int((keys == keys[-1]).sum()),
                                     ties_at_last_second_available=int((ordered == keys[-1]).sum())))
    write_rows(output / "manifest.csv", MANIFEST_FIELDS, manifest)
    write_rows(output / "availability.csv", AVAILABILITY_FIELDS, availability)


def verify_keys(output):
    same_file(output / "manifest.csv", FIXTURES / "manifest.csv")
    manifest = read_rows(FIXTURES / "manifest.csv")
    expected = [(stage, date(2019, month, d).isoformat()) for stage, month in MONTHS for d in DAYS]
    if [(r["stage"], r["id"]) for r in manifest] != expected:
        raise ValueError("unexpected dates or month assignments")
    for row in manifest:
        rel = f"keys/taxi-{row['id']}.u64le"
        if (row["source"], row["n"], row["w"], row["path"]) != ("taxi", str(N), str(W), rel):
            raise ValueError(f"unexpected fixture specification for {row['id']}")
        raw = (output / rel).read_bytes()
        if len(raw) != 8 * N or sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError(f"invalid fixture bytes for {rel}")


def unpack(output):
    for _, month in MONTHS:
        for d in DAYS:
            rel = f"keys/taxi-2019-{month:02d}-{d:02d}.u64le"
            raw = gzip.decompress((FIXTURES / (rel + ".gz")).read_bytes())
            (output / rel).write_bytes(raw)
    for name in ("manifest.csv", "answers.csv", "availability.csv", "sources.csv"):
        shutil.copyfile(FIXTURES / name, output / name)
    verify_keys(output)


def verify_oracle(output, *, save_answers=False):
    verify_keys(output)
    with tempfile.TemporaryDirectory(prefix="taxi-900-oracle-") as temp:
        workspace = Path(temp) / "fixtures"
        (workspace / "keys").mkdir(parents=True)
        shutil.copyfile(output / "manifest.csv", workspace / "manifest.csv")
        for row in read_rows(workspace / "manifest.csv"):
            shutil.copyfile(output / row["path"], workspace / row["path"])
        subprocess.run([sys.executable, str(CORPUS / "check.py"),
                        str(workspace), str(Path(temp) / "build")], check=True)
        same_file(workspace / "answers.csv", FIXTURES / "answers.csv")
        if save_answers:
            shutil.copyfile(workspace / "answers.csv", output / "answers.csv")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("unpack", "recreate", "verify"):
        cmd = commands.add_parser(command)
        cmd.add_argument("output", type=Path, help="directory for decompressed fixtures")
        if command == "recreate":
            cmd.add_argument("cache", type=Path, help="directory for official Parquet source files")
            cmd.add_argument("--offline", action="store_true", help="require both sources already in cache")
    args = parser.parse_args()
    output = args.output.resolve()
    if output == FIXTURES or FIXTURES in output.parents:
        parser.error("choose an output directory outside the archived fixtures")
    if args.command == "unpack":
        (output / "keys").mkdir(parents=True, exist_ok=True)
        unpack(output)
    elif args.command == "recreate":
        (output / "keys").mkdir(parents=True, exist_ok=True)
        args.cache.mkdir(parents=True, exist_ok=True)
        make_keys(args.cache, output, args.offline)
        same_file(output / "availability.csv", FIXTURES / "availability.csv")
        shutil.copyfile(FIXTURES / "sources.csv", output / "sources.csv")
        verify_oracle(output, save_answers=True)
    else:
        for name in ("answers.csv", "availability.csv", "sources.csv"):
            same_file(output / name, FIXTURES / name)
        verify_oracle(output)
    print(f"{len(DAYS) * len(MONTHS)} dated fixtures verified at width {W} in {output}")


if __name__ == "__main__":
    main()
