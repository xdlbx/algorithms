"""Fixed input identities, method inventory and reproducible randomized timing order."""
import csv
import hashlib
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODES = ("jit10", "jit11", "aot10")
WORKERS = ("A", "B")
KEYS = (
    "exact", "array-sort", "span-sort", "radix8", "radix11", "count4n", "bitmap",
    "progression", "gcd-bitmap", "gcd-count", "native-std", "native-vqsort",
    "native-pbbs-serial", "native-pbbs-parallel1", "sibling-one-spill",
)
RECORDS = (
    "record-exact", "record-array", "record-radix8", "record-native-std",
    "record-native-vqsort", "record-native-pbbs-serial", "record-bcl-index", "record-byte-radix",
)
ROUTES = {"trivial": "Trivial", "placed": "Placed", "range_fallback": "RangeFallback",
          "collision_fallback": "CollisionFallback"}


def rows(name):
    with (HERE / "fixtures" / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


@lru_cache(maxsize=1)
def fixtures():
    probes = defaultdict(list)
    for r in rows("nas-ranks.csv"):
        probes[f"nas-{r['class']}-{int(r['iteration']):02d}"].append(f"{r['key']}:{r['strict_rank']}")
    record_routes = {r["id"]: r["route"] for r in rows("record-routes.csv")}
    cases = {}
    for kind, name in (("keys", "manifest.csv"), ("records", "records.csv")):
        for r in rows(name):
            fid = r["id"]
            if fid in cases:
                raise ValueError(f"Duplicate fixture {fid}")
            r.update(kind=kind, n=int(r["n"]), probes="|".join(probes.get(fid, ())))
            if kind == "records":
                r.update(suite="gensort", expected_route=record_routes[fid])
            r["expected_route"] = ROUTES[r["expected_route"]]
            if r["suite"] == "nas" and len(probes[fid]) != 5:
                raise ValueError(f"Missing official NAS probes for {fid}")
            cases[fid] = r
    if len(cases) != 22 or sum(r["purpose"] == "timing" for r in cases.values()) != 20:
        raise ValueError("Study requires 20 timed and two correctness-only fixtures")
    return cases


def shuffled(items, *seed):
    def rank(item):
        key = "/".join(("exact-slot-dotnet-v1", *map(str, seed), item))
        return hashlib.sha256(key.encode("ascii")).digest()
    return sorted(items, key=rank)


def order(mode, worker, task):
    if mode not in MODES or (worker, task) not in (("A", "timing"), ("B", "timing"), ("check", "correctness")):
        raise ValueError("Unknown process for the preregistered design")
    selected = {i: f for i, f in fixtures().items() if f["purpose"] == task}
    result = []
    for rnd in ((1, 2, 3) if task == "timing" else (0,)):
        for fid in shuffled(selected, mode, worker, rnd, "fixtures"):
            methods = KEYS if selected[fid]["kind"] == "keys" else RECORDS
            result.extend((rnd, fid, m) for m in shuffled(methods, mode, worker, rnd, fid))
    return result


def job_files(mode, worker, task):
    sequence = order(mode, worker, task)
    fields = ("id", "kind", "n", "input", "expected", "input_sha256", "expected_sha256", "expected_route", "probes")
    cases = fixtures()
    ids = sorted({row[1] for row in sequence})
    return {
        "order.tsv": "".join(f"{r}\t{i}\t{m}\n" for r, i, m in sequence).encode(),
        "fixtures.tsv": "".join("\t".join(str(cases[i][f]) for f in fields) + "\n" for i in ids).encode(),
    }
