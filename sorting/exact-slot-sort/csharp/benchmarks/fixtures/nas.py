"""Validate all official ranks before widening the predeclared four IS inputs."""
from array import array
from collections import Counter
import subprocess
import sys

from common import LEAF, WORKLOADS, key_files, key_record, load_words, rows, save_words, sha, slot_route, table


def generate(build, out, archive=None, reuse=False):
    upstream = WORKLOADS / "nas"
    evidence, capture = build / "evidence", build / "build/capture"
    if not reuse:
        cmd = [sys.executable, upstream / "prepare.py", "--repo", LEAF.parents[1], "--build", build / "build",
               "--results", evidence, "--classes", "S", "W"]
        if archive is not None:
            if not archive.exists():
                raise FileNotFoundError(archive)
            cmd.extend(["--archive", archive])
        subprocess.run(cmd, check=True)
    captures = rows(evidence / "manifest.csv")
    ranks = rows(evidence / "expected-ranks.csv")
    references = rows(evidence / "official.csv")
    expected = [r for r in rows(upstream / "results/manifest.csv") if r["class"] in ("S", "W")]
    expected_ranks = [r for r in rows(upstream / "results/expected-ranks.csv") if r["class"] in ("S", "W")]
    if captures != expected or ranks != expected_ranks or len(captures) != 22 or len(ranks) != 100:
        raise ValueError("official capture verification failed")
    if [(r["class"], r["iterations"], r["threads"], r["verification"]) for r in references] != [
        ("S", "10", "1", "SUCCESSFUL"), ("W", "10", "1", "SUCCESSFUL")]:
        raise ValueError("missing unmodified official verification")
    for r in captures:
        if sha(capture / r["file"]) != r["sha256"]:
            raise ValueError(r["file"])
    records, checks = [], []
    for r in captures:
        if r["kind"] != "input":
            continue
        cls, iteration, n = r["class"], int(r["iteration"]), int(r["n"])
        keys = load_words(capture / r["file"], 32)
        if len(keys) != n:
            raise ValueError(r["file"])
        frequencies = Counter(keys)
        smaller = 0
        strict = {}
        for key in sorted(frequencies):
            strict[key] = smaller
            smaller += frequencies[key]
        probes = [p for p in ranks if p["class"] == cls and int(p["iteration"]) == iteration]
        if {int(p["probe"]) for p in probes} != set(range(5)) or any(
                keys[int(p["index"])] != int(p["key"]) or strict[int(p["key"])] != int(p["strict_rank"]) for p in probes):
            raise ValueError("indexed key or strict partial rank mismatch")
        checks.append(dict(class_id=cls, iteration=iteration, n=n, probes_verified=len(probes),
                           full_official_sorted_bytes="matched" if iteration == 10 else "not-produced",
                           official_verification="SUCCESSFUL"))
        if iteration in (1, 10):
            ordered = array("I", sorted(keys))
            if iteration == 10 and ordered != load_words(capture / f"{cls}-official-sorted-10.u32le", 32):
                raise ValueError("official full output mismatch")
            ident = f"nas-{cls}-{iteration:02d}"
            raw, result = key_files(out, ident)
            save_words(raw, keys)
            save_words(result, ordered)
            route, _ = slot_route(keys)
            records.append(key_record(out, ident, "nas", "reference", n, "timing", route))
    table(out / "nas-ranks.csv", "class iteration probe index key strict_rank", ranks)
    table(out / "nas-captures.csv", "class kind iteration n file sha256", captures)
    table(out / "nas-checks.csv", "class_id iteration n probes_verified full_official_sorted_bytes official_verification", checks)
    print("NASA verified 100 designated ranks, 2 official full outputs, and 4 widened fixtures", flush=True)
    return records
