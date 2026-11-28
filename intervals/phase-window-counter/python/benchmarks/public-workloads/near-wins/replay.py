"""Run two fresh JVMs on twelve new meter months using all eleven controls."""

import argparse, csv, hashlib, os, random, statistics, struct, subprocess, sys, zipfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from fixtures import COLUMNS, METHODS, occupancy, EPOCH
from verify import occupancy_sweep
from run import ROOT


def read_meter(file):
    digest = hashlib.sha256(file.read_bytes()).hexdigest()
    if digest != "9f84b46ade8a2d8e1286ec4b2b6c2987a45a755c59f263be3b3b3d10dfbda3ff":
        raise ValueError("UCI digest")
    samples = defaultdict(list)
    with zipfile.ZipFile(file) as z, z.open("household_power_consumption.txt") as f:
        next(f)
        for line in f:
            date, clock, power = line.split(b";", 3)[:3]
            day, month, year = map(int, date.split(b"/"))
            if (
                year not in (2009, 2010)
                or month > 6
                or power in (b"?", b"")
                or float(power) < 3
            ):
                continue
            xs = samples[year, month]
            if len(xs) < 256:
                h, m, s = map(int, clock.split(b":"))
                xs.append(
                    int((datetime(year, month, day, h, m, s) - EPOCH).total_seconds())
                )
            if len(samples) == 12 and all(len(x) == 256 for x in samples.values()):
                break
    assert len(samples) == 12 and all(
        len(xs) == 256 and xs == sorted(xs) for xs in samples.values()
    )
    return samples


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("meter_zip", type=Path)
    p.add_argument("warm_fixtures", type=Path)
    p.add_argument("classes", type=Path)
    p.add_argument("scratch", type=Path)
    p.add_argument("results", type=Path)
    a = p.parse_args()
    a.results.mkdir(exist_ok=True, parents=True)
    months = read_meter(a.meter_zip)
    lock = ROOT / "sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py"
    outcomes = {}
    evidence = []
    totals = []
    for worker in (1, 2):
        d = (a.scratch / f"worker{worker}").resolve()
        d.mkdir(parents=True, exist_ok=True)
        with (d / "schedule.csv").open("w", newline="") as f:
            wr = csv.writer(f, lineterminator="\n")
            wr.writerow(COLUMNS)
            warm = next(
                r
                for r in csv.DictReader((a.warm_fixtures / "schedule.csv").open())
                if r["family"] == "meter_61_1" and r["rep"] == "0"
            )
            raw = (a.warm_fixtures / warm["path"]).read_bytes()
            (d / warm["path"]).write_bytes(raw)
            wr.writerow([warm[k] for k in COLUMNS])
            for idx, ((year, month), xs) in enumerate(sorted(months.items()), 1):
                raw = struct.pack("<256Q", *xs)
                name = f"{year}-{month:02}.u64le"
                (d / name).write_bytes(raw)
                order = METHODS[:]
                random.Random(f"nearwin/{worker}/{year}/{month}").shuffle(order)
                count = occupancy(xs, 61, 1)
                assert count == occupancy_sweep(xs, 61, 1)
                outcomes[year, month] = (hashlib.sha256(raw).hexdigest(), count)
                wr.writerow(
                    [
                        "meter_61_1",
                        256,
                        61,
                        1,
                        idx,
                        name,
                        hashlib.sha256(raw).hexdigest(),
                        count,
                        "|".join(order),
                    ]
                )
        path = a.results / f"worker{worker}.csv"
        subprocess.run(
            [
                sys.executable,
                lock,
                os.environ.get("JAVA", "java"),
                "-Xms512m",
                "-Xmx512m",
                "-cp",
                a.classes.resolve(),
                "WarmService",
                a.warm_fixtures.resolve(),
                d,
                path.resolve(),
            ],
            check=True,
        )
        data = defaultdict(dict)
        for r in csv.DictReader(path.open()):
            rep = int(r["rep"])
            if not rep:
                continue
            date = sorted(months)[rep - 1]
            assert int(r["result"]) == outcomes[date][1]
            elapsed = int(r["elapsed_ns"])
            calls = int(r["calls"])
            ns = elapsed / calls
            data[date][r["method"]] = (
                ns,
                ns >= 1000 or (calls >= 16 and elapsed >= 20000),
            )
        for year in (2009, 2010):
            ratios = []
            wins = []
            resolved = []
            for month in range(1, 7):
                dr = data[year, month]
                assert set(dr) == set(METHODS)
                candidate, ok = dr["anchor-mask"]
                rival = min(
                    (k for k in dr if k != "anchor-mask"), key=lambda k: dr[k][0]
                )
                best, rival_ok = dr[rival]
                frac = candidate / best
                evidence.append(
                    [
                        worker,
                        year,
                        month,
                        *outcomes[year, month],
                        rival,
                        candidate,
                        best,
                        frac,
                        int(frac < 1),
                        int(ok and rival_ok),
                    ]
                )
                ratios.append(frac)
                wins.append(frac < 1)
                resolved.append(ok and rival_ok)
            totals.append(
                [
                    worker,
                    year,
                    statistics.median(ratios),
                    sum(wins),
                    ",".join(str(i) for i in range(1, 7) if not wins[i - 1]) or "none",
                    sum(resolved),
                ]
            )
    for name, head, rows in [
        (
            "paired.csv",
            "worker,year,month,sha256,result,fastest_other,candidate_ns,fastest_other_ns,candidate_over_fastest,won,resolved",
            evidence,
        ),
        (
            "summary.csv",
            "worker,year,median_fraction,wins,losing_months,resolved",
            totals,
        ),
    ]:
        with (a.results / name).open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(head.split(","))
            w.writerows(rows)
    print(totals)


if __name__ == "__main__":
    main()
