"""Reconstruct event windows from original UCI and USGS distributions or the saved event sample."""

import argparse
import csv
from datetime import datetime
import hashlib
import io
from pathlib import Path
import random
import struct
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
UCI = "https://archive.ics.uci.edu/static/public/235/individual+household+electric+power+consumption.zip"
USGS = "https://earthquake.usgs.gov/fdsnws/event/1/query"
SETTINGS = {
    "meter": [(60, 1), (61, 1), (300, 5), (900, 6)],
    "quakes": [(60, 1), (300, 1), (900, 2), (3600, 3)],
}
METHODS = "anchor-mask phase-window anchor-scalar anchor-difference endpoint-sweep dense-difference bitset direct early-proof separated crowded".split()
N = 256
COLUMNS = "family,n,w,c,rep,path,sha256,expected,methods".split(",")
EPOCH = datetime(1970, 1, 1)


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def read_source(data, results, meter_zip):
    data.mkdir(parents=True, exist_ok=True)
    pins = {
        r["file"]: r["sha256"]
        for r in csv.DictReader((HERE / "source-digests.csv").open())
    }

    def fetch(name, url, local=None):
        file = local or data / name
        if not file.exists():
            urllib.request.urlretrieve(url, file)
        if sha(file.read_bytes()) != pins[name]:
            raise ValueError(
                f"Update detected at {url}; use the retained sampled seconds for offline replay"
            )
        return file

    meter = fetch("household.zip", UCI, meter_zip)
    samples = {}
    with zipfile.ZipFile(meter) as archive, archive.open(
        "household_power_consumption.txt"
    ) as f:
        next(f)
        for raw in f:
            date, clock, power = raw.split(b";", 3)[:3]
            day, mo, year = map(int, date.split(b"/"))
            if (
                year not in (2007, 2008)
                or mo > 6
                or power in (b"?", b"")
                or float(power) < 3
            ):
                continue
            stage = "discovery" if year == 2007 else "confirmation"
            a = samples.setdefault(("meter", stage, mo), [])
            if len(a) < N:
                h, m, s = map(int, clock.split(b":"))
                a.append(
                    int((datetime(year, mo, day, h, m, s) - EPOCH).total_seconds())
                )
            if len(samples) == 12 and all(len(a) == N for a in samples.values()):
                break
    for mo in range(1, 13):
        nxt = "2020-01-01" if mo == 12 else f"2019-{mo+1:02}-01"
        url = f"{USGS}?format=csv&starttime=2019-{mo:02}-01&endtime={nxt}&minmagnitude=2.5&eventtype=earthquake&orderby=time-asc&limit=256"
        stage = "discovery" if mo <= 6 else "confirmation"
        file = fetch(f"usgs-2019-{mo:02}.csv", url)
        with file.open() as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == N and len({r["id"] for r in rows}) == N
        assert all(
            r["type"] == "earthquake"
            and float(r["mag"]) >= 2.5
            and r["time"].startswith(f"2019-{mo:02}-")
            for r in rows
        )
        samples["quakes", stage, mo if mo <= 6 else mo - 6] = [
            int((datetime.fromisoformat(r["time"][:19]) - EPOCH).total_seconds())
            for r in rows
        ]
    with results.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["source", "panel", "rep", "event_seconds"])
        for (source, stage, rep), keys in sorted(samples.items()):
            assert len(keys) == N and keys == sorted(keys)
            w.writerow([source, stage, rep, " ".join(map(str, keys))])


def occupancy(keys, w, c):
    """Try every phase using the physical bin numbers for its observations."""
    count = 0
    for p in range(w):
        last = None
        run = 0
        for x in keys:
            b = (x - p) // w
            run = run + 1 if b == last else 1
            if run > c:
                break
            last = b
        else:
            count += 1
    return count


def generate(events, dest, pilot=False):
    samples = {
        (r["source"], r["panel"], int(r["rep"])): list(
            map(int, r["event_seconds"].split())
        )
        for r in csv.DictReader(events.open())
    }
    if len(samples) != 24:
        raise ValueError("expected 24 event months")
    for stage in ("discovery", "confirmation", "warm"):
        directory = dest / stage
        directory.mkdir(parents=True, exist_ok=True)
        with (directory / "schedule.csv").open("w", newline="") as f:
            out = csv.writer(f, lineterminator="\n")
            out.writerow(COLUMNS)
            for rep in range(7):
                blocks = []
                for src, settings in SETTINGS.items():
                    if stage == "warm" or rep == 0:
                        rng = random.Random(f"intervals/public/warm/{src}/{rep}")
                        steps = [
                            (
                                rng.randint(35, 85)
                                if src == "meter"
                                else rng.randint(1, 600)
                            )
                            for _ in range(N)
                        ]
                        keys = []
                        t = 123456789
                        for step in steps:
                            t += step
                            keys.append(t)
                    else:
                        keys = samples[src, stage, rep]
                    assert keys == sorted(keys) and len(keys) == N
                    raw = struct.pack(f"<{N}Q", *keys)
                    name = f"{src}-{rep}.u64le"
                    (directory / name).write_bytes(raw)
                    for w, c in settings:
                        family = f"{src}_{w}_{c}"
                        names = METHODS[:9] if pilot else METHODS[:]
                        random.Random(f"order/{stage}/{family}/{rep}").shuffle(names)
                        blocks.append(
                            [
                                family,
                                N,
                                w,
                                c,
                                rep,
                                name,
                                sha(raw),
                                occupancy(keys, w, c),
                                "|".join(names),
                            ]
                        )
                random.Random(f"blocks/{stage}/{rep}").shuffle(blocks)
                out.writerows(blocks)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("dest", type=Path)
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--upstream", type=Path)
    ap.add_argument("--meter-zip", type=Path)
    args = ap.parse_args()
    args.dest.mkdir(parents=True, exist_ok=True)
    events = HERE / "sampled-seconds.csv"
    if args.upstream:
        file = args.dest / "sampled-seconds.csv"
        read_source(args.upstream, file, args.meter_zip)
        if events.exists() and file.read_bytes() != events.read_bytes():
            raise ValueError("date sample changed")
        events = file
    generate(events, args.dest, args.pilot)


if __name__ == "__main__":
    main()
