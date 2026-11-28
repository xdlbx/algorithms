"""Reproduce blinded event windows from original, checksum-verified public archives."""

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import gzip
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
PHYSIO = "https://physionet.org/files/nsrdb/1.0.0/"
GOOGLE = "https://storage.googleapis.com/clusterdata-2011-2/"
METER = "https://archive.ics.uci.edu/static/public/235/individual+household+electric+power+consumption.zip"
METER_HASH = "9f84b46ade8a2d8e1286ec4b2b6c2987a45a755c59f263be3b3b3d10dfbda3ff"
# Standard isqrs values in lib/ecgmap.h of the PhysioNet WFDB library.
BEATS = set(range(1, 14)) | {25, 30, 31, 34, 35, 38, 41}
PARAMS = {
    "ecg": [(128, 2), (640, 6), (640, 8), (1280, 15)],
    "cluster": [(10, 1), (50, 4), (600, 24), (3000, 120)],
    "meter": [(60, 1), (61, 1), (300, 5), (900, 6)],
}
SHARDS = {
    "discovery": [24, 48, 72, 96, 120, 144, 168, 192],
    "confirmation": [280, 304, 328, 352, 376, 400, 424, 448],
}


def fingerprint(p):
    h = sha256()
    with p.open("rb") as fi:
        for block in iter(lambda: fi.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def main():
    import wfdb

    if wfdb.__version__ != "4.3.0":
        raise RuntimeError("pinned WFDB Python version is 4.3.0")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--local-meter", type=Path)
    parser.add_argument("--offline", action="store_true")
    a = parser.parse_args()
    a.cache.mkdir(parents=True, exist_ok=True)
    (a.dest / "keys").mkdir(parents=True, exist_ok=True)
    ref = {}
    pinfile = HERE / "sources.csv"
    if pinfile.exists():
        ref = {r["name"]: r["sha256"] for r in csv.DictReader(pinfile.open())}
    seen = {}

    def fetch(url, name, expected=None, local=None):
        p = a.cache / name
        p.parent.mkdir(exist_ok=True, parents=True)
        if not p.exists():
            if local:
                shutil.copyfile(local, p)
            elif a.offline:
                raise FileNotFoundError(p)
            else:
                partial = p.with_suffix(p.suffix + ".partial")
                urllib.request.urlretrieve(url, partial)
                partial.replace(p)
        h = fingerprint(p)
        if (name in ref and ref[name] != h) or (expected and h != expected):
            raise ValueError("source digest mismatch: " + name)
        seen[name] = (url, h, p.stat().st_size)
        return p

    def sums(path):
        d = {}
        for line in path.read_text().splitlines():
            pair = line.split()
            if len(pair) == 2:
                d[pair[1].lstrip("*")] = pair[0]
        return d

    ecg_sums = sums(fetch(PHYSIO + "SHA256SUMS.txt", "ecg/SHA256SUMS.txt"))
    records = sorted(
        fetch(PHYSIO + "RECORDS", "ecg/RECORDS", ecg_sums.get("RECORDS"))
        .read_text()
        .splitlines()
    )
    if len(records) != 18 or len(set(records)) != 18:
        raise ValueError("unexpected ECG inventory")
    gs_sums = sums(fetch(GOOGLE + "SHA256SUM", "cluster/SHA256SUM"))
    fetch(GOOGLE + "schema.csv", "cluster/schema.csv", gs_sums.get("schema.csv"))
    source_files = []
    for record in records[:8] + records[10:]:
        for ext in (".atr", ".hea"):
            name = record + ext
            source_files.append((PHYSIO + name, "ecg/" + name, ecg_sums[name]))
    for ss in SHARDS.values():
        for s in ss:
            remote = f"job_events/part-{s:05}-of-00500.csv.gz"
            source_files.append((GOOGLE + remote, "cluster/" + remote, gs_sums[remote]))
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(lambda t: fetch(*t), source_files))
    meter = fetch(METER, "meter/household.zip", METER_HASH, a.local_meter)
    rows = []

    def emit(source, stage, identifier, xs, n):
        if (
            len(xs) != n
            or any(x < 0 for x in xs)
            or any(x > y for x, y in zip(xs, xs[1:]))
        ):
            raise ValueError((source, stage, identifier))
        file = Path("keys") / f"{source}-{identifier}.u64le"
        raw = struct.pack("<" + "Q" * n, *xs)
        (a.dest / file).write_bytes(raw)
        for w, c in PARAMS[source]:
            rows.append(
                (source, stage, identifier, n, w, c, str(file), sha256(raw).hexdigest())
            )

    for stage, group in [("discovery", records[:8]), ("confirmation", records[10:])]:
        for rec in group:
            p = a.cache / "ecg" / rec
            if wfdb.rdheader(str(p)).fs != 128:
                raise ValueError(rec)
            ann = wfdb.rdann(str(p), "atr", return_label_elements=["label_store"])
            xs = [
                int(t)
                for t, label in zip(ann.sample, ann.label_store)
                if int(t) >= 128 * 3600 and int(label) in BEATS
            ]
            emit("ecg", stage, rec, xs[:2048], 2048)
    for stage, group in SHARDS.items():
        for shard in group:
            name = f"part-{shard:05}-of-00500.csv.gz"
            with gzip.open(
                a.cache / "cluster/job_events" / name, "rt", newline=""
            ) as f:
                raw = [
                    int(r[0])
                    for r in csv.reader(f)
                    if r[3] == "0" and r[1] == "" and int(r[0]) > 0
                ]
            if raw != sorted(raw):
                raise ValueError("job events not chronological: " + name)
            emit("cluster", stage, f"{shard:05}", [t // 100000 for t in raw[:256]], 256)
    month = {}
    with zipfile.ZipFile(meter) as archive, archive.open(
        "household_power_consumption.txt"
    ) as f:
        next(f)
        for line in f:
            date, clock, power = line.split(b";", 3)[:3]
            dd, mm, yyyy = map(int, date.split(b"/"))
            if (
                yyyy not in (2007, 2008)
                or mm < 7
                or power in (b"?", b"")
                or float(power) < 3
            ):
                continue
            batch = month.setdefault((yyyy, mm), [])
            if len(batch) < 256:
                h, m, s = map(int, clock.split(b":"))
                batch.append(
                    (datetime(yyyy, mm, dd, h, m, s) - datetime(1970, 1, 1))
                    // timedelta(seconds=1)
                )
            if len(month) == 12 and all(len(v) == 256 for v in month.values()):
                break
    for year in (2007, 2008):
        for m in range(7, 13):
            emit(
                "meter",
                "discovery" if year == 2007 else "confirmation",
                f"{year}-{m:02}",
                month[year, m],
                min(256, len(month[year, m])),
            )
    assert len(rows) == 176
    for filename, cols, items in [
        ("manifest.csv", "source,stage,id,n,w,c,path,sha256", rows),
        (
            "primary-manifest.csv",
            "source,stage,id,n,w,c,path,sha256",
            [r for r in rows if r[0] != "meter" or r[3] == 256],
        ),
        (
            "input-availability.csv",
            "source,stage,id,planned_n,available_used_n,status",
            sorted(
                {
                    (
                        r[0],
                        r[1],
                        r[2],
                        2048 if r[0] == "ecg" else 256,
                        r[3],
                        "complete" if r[3] in (256, 2048) else "incomplete-diagnostic",
                    )
                    for r in rows
                }
            ),
        ),
        (
            "sources.csv",
            "name,url,sha256,bytes",
            [(k, *v) for k, v in sorted(seen.items())],
        ),
    ]:
        with (a.dest / filename).open("w", newline="") as f:
            wr = csv.writer(f, lineterminator="\n")
            wr.writerow(cols.split(","))
            wr.writerows(items)
    print(
        "Prepared 44 unique input vectors and 176 query rows; timings and results not inspected."
    )


if __name__ == "__main__":
    main()
