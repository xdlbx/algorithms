"""Fixed method inventory, endpoints, inputs and timing schedule."""
import csv
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODES = {"interpreter": ("--disable-yjit", "--disable-zjit"), "yjit": ("--yjit",), "zjit": ("--zjit",)}
STAGES = {"discovery": "2019-03", "confirmation": "2019-09"}
DAYS = ("03", "06", "09", "12", "15", "18", "21", "24")
WORKERS = ("A", "B")
INPUTS = ("packed", "ordinary")
SOURCE = ("pure-rank", "pure-histogram", "peak-pair", "folded-scan", "residue-sweep")
LEGACY = ("hist", "bank4", "bank8", "merge", "chronological", "shared4", "shared8", "shared16")
EXTRA = ("explicit4", "explicit8", "explicit16", "rolling", "fused", "explicit8-u32", "explicit8-scalar")
KERNELS = ("rank",) + LEGACY + EXTRA
METHODS = SOURCE + tuple(prefix + k for prefix in ("ext-", "fiddle-") for k in KERNELS)
INDEPENDENT = tuple(m for m in METHODS if m not in ("pure-rank", "ext-rank", "fiddle-rank"))
ENDPOINTS = {
    "extension-independent": ("ext-rank", INDEPENDENT),
    "fiddle-independent": ("fiddle-rank", INDEPENDENT),
    "ruby-independent": ("pure-rank", INDEPENDENT),
    "extension-all": ("ext-rank", tuple(m for m in METHODS if m != "ext-rank")),
    "extension-own-controls": ("ext-rank", tuple("ext-" + k for k in LEGACY + EXTRA)),
    "fiddle-legacy": ("fiddle-rank", SOURCE[1:] + tuple("fiddle-" + k for k in LEGACY)),
    "same-rank-boundary": ("ext-rank", ("fiddle-rank",)),
    "ruby-source": ("pure-rank", SOURCE[1:]),
}
ROUNDS, MIN_CALLS, MAX_CALLS, TARGET_NS = 3, 3, 100, 1_000_000


def read(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def write(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def fixtures(directory, stage):
    wanted = {f"{STAGES[stage]}-{day}" for day in DAYS}
    def lookup(name):
        rows = [r for r in read(directory / name) if r["stage"] == stage]
        table = {r["id"]: r for r in rows}
        if set(table) != wanted or len(rows) != len(wanted):
            raise ValueError(f"Missing, duplicated or unexpected dates in {name}")
        if any((r["source"], r["n"], r["w"]) != ("taxi", "32768", "60") for r in rows):
            raise ValueError("Incorrect data selection")
        return table
    inputs, answers = lookup("manifest.csv"), lookup("answers.csv")
    return {d: dict(row, profile=answers[d]["profile"]) for d, row in inputs.items()}


def shuffled(items, seed):
    return sorted(items, key=lambda x: sha256(f"{seed}/{x}".encode()).digest())


def schedule(mode, worker, stage):
    dates = [f"{STAGES[stage]}-{day}" for day in DAYS]
    for round_ in range(1, ROUNDS + 1):
        salt = f"ruby-packed-60/v1/{worker}/{stage}/{mode}/{round_}"
        for date in shuffled(dates, salt):
            day = f"{salt}/{date}"
            for rep in shuffled(INPUTS, day):
                for method in shuffled(METHODS, f"{day}/{rep}"):
                    yield round_, date, rep, method
