"""Build, measure or replay the preregistered checked-sibling comparison."""

import argparse
import csv
from fractions import Fraction
import hashlib
import importlib.util
import os
from pathlib import Path
import random
import statistics
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
CORPUS = HERE.parents[1] / "corpus"
ROOT = HERE.parents[5]
SOURCES = {
    "discovery": ("2019-01", "3ad95f39714bfc9864219e69e577f119925c6ba32d384ac68d40bdad1dc7726d"),
    "confirmation": ("2019-05", "6001f518a5871ec7e85b856075cab5b41a76791b2e6adced7e299cf26d125daa"),
}
DAYS = (2, 5, 8, 11, 14, 17, 20, 23)
METHODS = ("candidate", "shipped", "sibling-guarded", "sibling-unchecked",
           "stream8-u16", "stream8-u32", "explicit8-u32")
CONTROLS = ("shipped", "stream8-u16", "stream8-u32", "explicit8-u32")


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def read_csv(path):
    with path.open(newline="") as source:
        return list(csv.DictReader(source))


def prepare(stage, work):
    spec = importlib.util.spec_from_file_location("taxi_corpus", CORPUS / "prepare.py")
    corpus = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(corpus)
    month, pin = SOURCES[stage]
    filename = f"yellow_tripdata_{month}.parquet"
    path = work / filename
    if not path.exists():
        with tempfile.TemporaryDirectory(dir=work) as directory:
            tmp = Path(directory) / filename
            subprocess.run(["curl", "-fsSL", "--retry", "2", corpus.BASE + filename, "-o", tmp], check=True)
            if digest(tmp) != pin:
                raise ValueError("changed TLC source")
            tmp.replace(path)
    if digest(path) != pin or corpus.DAYS != DAYS or corpus.SIZE != 32768:
        raise ValueError("source or extraction contract changed")
    with (work / f"{stage}-fixtures.csv").open("w", newline="") as destination:
        writer = csv.writer(destination, lineterminator="\n")
        writer.writerow(("date", "n", "sha256", "profile"))
        for day, values in corpus.extract(path, int(month[-2:])).items():
            if len(values) != 32768:
                raise ValueError("short group")
            date = f"{month}-{day:02d}"
            fixture = work / f"{date}.u64le"
            fixture.write_bytes(struct.pack("<32768Q", *values))
            profile = subprocess.check_output([work / "oracle", fixture, "300"], text=True).strip()
            writer.writerow((date, len(values), digest(fixture), profile))


def schedule(stage, worker):
    rng = random.Random(f"checked-rank-repair-v1/{stage}/{worker}")
    dates = [f"{SOURCES[stage][0]}-{day:02d}" for day in DAYS]
    rng.shuffle(dates)
    for date in dates:
        for round_no in range(10):
            methods = list(METHODS)
            rng.shuffle(methods)
            for order, method in enumerate(methods):
                yield date, round_no, order, method


def run(stage, worker, work):
    fixtures = {row["date"]: row for row in read_csv(work / f"{stage}-fixtures.csv")}
    for date, row in fixtures.items():
        if digest(work / f"{date}.u64le") != row["sha256"]:
            raise ValueError("changed fixture")
    lines = [f'{date} {rnd} {order} {method} {fixtures[date]["profile"]}'
             for date, rnd, order, method in schedule(stage, worker)]
    output = subprocess.check_output([work / "bench", work], input="\n".join(lines) + "\n", text=True)
    (work / f"{stage}-{worker}.csv").write_text(output)


def summarize(stage, directory, *, verbose=True):
    outcomes = []
    for worker in ("A", "B"):
        rows = read_csv(directory / f"{stage}-{worker}.csv")
        expected = [cell for cell in schedule(stage, worker) if cell[1]]
        grouped = {}
        if len(rows) != len(expected):
            raise ValueError("incomplete worker")
        for row, cell in zip(rows, expected):
            date, rnd, order, method = cell
            if (row["date"], int(row["round"]), int(row["order"]), row["method"]) != cell:
                raise ValueError("worker schedule mismatch")
            if int(row["calls"]) != 64 or int(row["elapsed_ns"]) < 64000:
                raise ValueError("unresolved or incomplete timing")
            grouped.setdefault((date, rnd), {})[method] = Fraction(int(row["elapsed_ns"]), 64)
        ratios, dates = [], {}
        relatives = {name: [] for name in ("shipped", "sibling-guarded", "sibling-unchecked")}
        for (date, _), timings in grouped.items():
            ratio = timings["candidate"] / min(timings[m] for m in CONTROLS)
            ratios.append(ratio)
            dates.setdefault(date, []).append(ratio)
            for name in relatives:
                relatives[name].append(timings["candidate"] / timings[name])
        median = statistics.median(ratios)
        wins = sum(statistics.median(values) < 1 for values in dates.values())
        outcomes.append(wins == 8 and median <= Fraction(9, 10))
        if verbose:
            print(stage, worker, f"{wins}/8", f"candidate/fastest={float(median):.5f}",
                  *(f"candidate/{name}={float(statistics.median(values)):.5f}"
                    for name, values in relatives.items()))
    return all(outcomes)


def build(work):
    compiler = os.environ.get("CXX", "clang++")
    includes = [HERE.parent, ROOT / "intervals/rank-raster-profile/cpp",
                ROOT / "intervals/peak-pair-profile/python/benchmarks/native"]
    base = [compiler, "-std=c++20", *(word for path in includes for word in ("-I", path))]
    subprocess.run([*base, "-O3", "-march=native", HERE / "bench.cpp", "-o", work / "bench"], check=True)
    subprocess.run([*base, "-O2", CORPUS / "oracle.cpp", "-o", work / "oracle"], check=True)
    subprocess.run([*base, "-O1", "-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer",
                    HERE / "test.cpp", "-o", work / "test"], check=True)
    subprocess.run([work / "test"], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "discovery", "confirmation", "verify"))
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    work = args.work.resolve()
    if args.action == "verify":
        passed = summarize("discovery", work)
        if passed:
            summarize("confirmation", work)
        elif any(work.glob("confirmation-*.csv")):
            raise ValueError("confirmation opened after discovery miss")
    else:
        work.mkdir(exist_ok=True, parents=True)
        if args.action == "build":
            build(work)
        else:
            if args.action == "confirmation" and not summarize("discovery", work, verbose=False):
                raise SystemExit("discovery missed the preregistered gate")
            prepare(args.action, work)
            for worker in ("A", "B"):
                run(args.action, worker, work)
            summarize(args.action, work)
