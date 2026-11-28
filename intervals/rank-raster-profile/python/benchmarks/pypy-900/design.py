"""Fixed inputs, eligible methods and timing order for the 900-second study."""
import csv
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODES = ("pypy-jit", "pypy-nojit", "cpython")
WORKERS = ("A", "B")
MONTH = {"discovery": "2019-03", "confirmation": "2019-09"}
DAYS = ("02", "05", "08", "11", "14", "17", "20", "23")
CANDIDATE = "pure-rank"
SOURCE = ("pure-histogram", "peak-pair", "folded-scan", "residue-sweep",
          "rolling-frequency", "fused-frequency-cdf", "bisect-phase",
          "bounded-frequency-pairs", "bounded-cursor-pairs")
COMPILED = ("native-hist", "native-bank4", "native-bank8", "native-merge",
            "native-chronological", "native-shared4", "native-shared8", "native-shared16")
NUMPY = ("numpy-hist", "numpy-hist32", "numpy-boundaries", "numpy-packed-hist")
ROUNDS = 3
MIN_CALLS, MAX_CALLS, TARGET_NS = 3, 100, 3_000_000


def scopes(mode):
    independent = SOURCE + COMPILED
    siblings = ("native-rank",)
    if mode == "cpython":
        independent += NUMPY
        siblings += ("numpy-ends",)
    return {"legacy-histogram": ("pure-histogram",), "python-source": SOURCE,
            "independent": independent, "all": independent + siblings}


def read_rows(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def cases(directory, stage):
    """Match archived results and inputs by their identity, independent of CSV order."""
    def by_id(name):
        rows = [r for r in read_rows(directory / name) if r["stage"] == stage]
        result = {r["id"]: r for r in rows}
        wanted = {f"{MONTH[stage]}-{day}" for day in DAYS}
        if len(rows) != len(wanted) or result.keys() != wanted:
            raise ValueError(f"{name}: unexpected dates in {stage}")
        for row in rows:
            if (row["source"], row["n"], row["w"]) != ("taxi", "32768", "900"):
                raise ValueError(f"{name}: wrong workload for {row['id']}")
        return result

    manifests, answers = by_id("manifest.csv"), by_id("answers.csv")
    return {date: dict(row, profile=answers[date]["profile"]) for date, row in manifests.items()}


def shuffled(values, seed):
    # Digest ordering gives CPython and PyPy the same schedule without RNG state.
    return sorted(values, key=lambda value: hashlib.sha256(f"{seed}/{value}".encode()).digest())


def schedule(mode, worker, stage):
    dates = [f"{MONTH[stage]}-{day}" for day in DAYS]
    methods = (CANDIDATE,) + scopes(mode)["all"]
    for batch in range(1, ROUNDS + 1):
        seed = f"pypy-900/v1/{mode}/{worker}/{stage}/{batch}"
        for date in shuffled(dates, seed):
            for method in shuffled(methods, f"{seed}/{date}"):
                yield batch, date, method
