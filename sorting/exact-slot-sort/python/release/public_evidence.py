"""Offline release evidence checks. Protocol adapters bind paired trials to public inputs."""
from argparse import ArgumentParser
from collections import defaultdict
import csv
from datetime import datetime, timezone
from fractions import Fraction
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
from statistics import median
import struct
import sys

# The release workflow uses python -I in a detached clone. Import only from
# the verifier's own checkout, independently of the caller's working directory.
if sys.flags.isolated:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from rank_raster_evidence import validate_rank_raster
from cap_select_evidence import validate_cap_and_select


def checked(condition, message):
    if not condition:
        raise ValueError("public release evidence: " + message)


def csvrows(path):
    checked(path.is_file() and path.resolve() == path, f"missing physical CSV: {path}")
    with path.open(newline="", encoding="utf8") as stream:
        return list(csv.DictReader(stream))


def pinned(path, digest):
    checked(path.is_file() and path.resolve() == path and sha256(path.read_bytes()).hexdigest() == digest,
            f"unexpected source or sample fingerprint in {path}")


def paired_arm(trials, candidate, expected_methods, expected_inputs, *, frozen_maximum=None):
    """Return the exact paired median. Repeats, missing rivals and unverified answers cannot pass."""
    checked(set(trials) == set(expected_inputs), "missing or repeated independent fixtures")
    ratios = []
    for key, expected in expected_inputs.items():
        obs = trials[key]
        checked(set(obs) == expected_methods, f"missing or unrecognized rivals for input {key}")
        for name, (elapsed, calls, actual) in obs.items():
            checked(elapsed > 0 and calls > 0 and actual == expected, f"incorrect result or timing for {name}")
        ns = {name: Fraction(r[0], r[1]) for name, r in obs.items()}
        best = min(ns[m] for m in ns if m != candidate)
        # Resolve the candidate and all alternatives tied at the minimum.
        for name in [candidate] + [m for m in ns if m != candidate and ns[m] == best]:
            elapsed, calls, _ = obs[name]
            checked(ns[name] >= 1000 or (calls >= 16 and elapsed >= 20000), "timer-unresolved trial")
        checked(ns[candidate] < best, f"candidate fails to beat an applicable control on input {key}")
        ratios.append(ns[candidate] / best)
    fraction = median(ratios)
    if frozen_maximum is not None:
        checked(fraction <= frozen_maximum, "paired median missed the frozen threshold")
    return fraction


EVENTS = {
    "inputs": "da6f896c4e0116fdc6ddccef44ac1217d00b401a6c7d3da238355db8a4ced2a7",
    "sources": "d08944d3ea22aa075e3b1726d08b23261522dabd7e24184f65a00033dd2e4cb6",
}
METHODS = set("anchor-mask phase-window anchor-scalar anchor-difference endpoint-sweep dense-difference bitset direct early-proof separated crowded".split())
SETTINGS = {"meter": {(60, 1), (61, 1), (300, 5), (900, 6)}, "quakes": {(60, 1), (300, 1), (900, 2), (3600, 3)}}
STAGES = ("discovery", "confirmation")


def occupancy(keys, width, capacity):
    valid = 0
    for phase in range(width):
        prev = None
        run = 0
        for x in keys:
            bucket = (x - phase) // width
            run = run + 1 if bucket == prev else 1
            if run > capacity:
                break
            prev = bucket
        else:
            valid += 1
    return valid


def event_inputs(base, source, n, width, cap):
    pinned(base / "sampled-seconds.csv", EVENTS["inputs"])
    pinned(base / "source-digests.csv", EVENTS["sources"])
    answers = {p: {} for p in STAGES}
    seen = set()
    for r in csvrows(base / "sampled-seconds.csv"):
        if r["source"] != source:
            continue
        stage, rep = r["panel"], int(r["rep"])
        checked(stage in STAGES and rep in range(1, 7) and rep not in answers[stage], "duplicate month")
        keys = list(map(int, r["event_seconds"].split()))
        checked(len(keys) == n and keys == sorted(keys), "invalid event fixture")
        year = (2007 if stage == "discovery" else 2008) if source == "meter" else 2019
        month = rep + (6 if source == "quakes" and stage == "confirmation" else 0)
        for t in keys:
            date = datetime.fromtimestamp(t, timezone.utc)
            checked((date.year, date.month) == (year, month), "event outside its declared independent month")
        digest = sha256(struct.pack(f"<{n}Q", *keys)).hexdigest()
        checked(digest not in seen, "discovery and confirmation reuse input bytes")
        seen.add(digest)
        answers[stage][rep] = (occupancy(keys, width, cap), digest)
    checked(all(set(v) == set(range(1, 7)) for v in answers.values()), "six distinct months required per arm")
    return answers


def recorded_events(root, leaf, language, spec):
    source, n, w, c = (spec.get(k) for k in ("source", "n", "w", "c"))
    checked(type(n) is int and type(w) is int and type(c) is int and n == 256 and (w,c) in SETTINGS.get(source, set()),
            "unregistered recorded-event cell")
    candidates = {"anchor-mask-counter": "anchor-mask", "phase-window-counter": "phase-window"}
    checked(leaf.parent.name == "intervals" and leaf.name in candidates, "algorithm is absent from recorded-event study")
    candidate = candidates[leaf.name]
    base = root / "intervals/phase-window-counter/python/benchmarks/public-workloads"
    inputs = event_inputs(base, source, n, w, c)
    family = f"{source}_{w}_{c}"
    digests = set()
    for series in (base / "results", base / "results/repeat"):
        summaries = [r for r in csvrows(series / "summary.csv") if
                     (r["language"], r["algorithm"], r["source"], int(r["n"]), int(r["w"]), int(r["c"])) ==
                     (language, leaf.name, source, n, w, c)]
        checked(len(summaries) == 1, "missing or duplicate named public benchmark summary")
        summary = summaries[0]
        checked(summary["external_pass"] == "1" and summary["timing_resolved"] == "1",
                "summary rejected this cell or marked it timing-unresolved")
        for stage in STAGES:
            path = series / f"{language}-{stage}.csv"
            raw = csvrows(path)
            fingerprint = sha256(path.read_bytes()).hexdigest()
            checked(fingerprint not in digests, "one timing file reused as an independent worker or arm")
            digests.add(fingerprint)
            trials = defaultdict(dict)
            for r in raw:
                if r["family"] != family or int(r["rep"]) == 0:
                    continue
                rep, method = int(r["rep"]), r["method"]
                checked(rep in inputs[stage] and method not in trials[rep], "unrecognized or duplicate measured row")
                expected, digest = inputs[stage][rep]
                checked((int(r["n"]), int(r["w"]), int(r["c"])) == (n, w, c)
                        and r.get("language", language).lower() == language and r.get("sha256", digest) == digest
                        and r.get("verified", "yes") == "yes", "row points to a different or unverified fixture")
                trials[rep][method] = (int(r["elapsed_ns"]), int(r["calls"]), int(r["result"]))
            # recorded-events-v1 preregistered a ten percent reduction.
            frac = paired_arm(trials, candidate, METHODS, {i: a[0] for i,a in inputs[stage].items()},
                              frozen_maximum=Fraction(9, 10))
            checked(summary[stage + "_wins"] == "6" and
                    isclose(float(frac), float(summary[stage + "_fraction"]), rel_tol=1e-12, abs_tol=1e-15),
                    "summary disagrees with the raw six-pair result")


# Adding a public protocol requires its audited adapter and validation tests.
PROTOCOLS = {"recorded-events-v1": recorded_events, "rank-raster-tlc-v1": validate_rank_raster,
             "wikimedia-capped-ranks-v1": validate_cap_and_select}


def validate(leaf, manifest):
    released = manifest.get("qualified")
    checked(isinstance(released, list) and len(set(released)) == len(released), "invalid qualification list")
    if not released:
        return
    checked(manifest.get("release_evidence") == "public-workloads", "a qualified entry lacks external public evidence")
    for language in released:
        spec = manifest.get("entries", {}).get(language, {}).get("public_evidence")
        checked(isinstance(spec, dict), f"missing named public evidence for {leaf.name}/{language}")
        protocol = PROTOCOLS.get(spec.get("protocol"))
        checked(protocol is not None, "unknown external benchmark protocol")
        protocol(leaf.parents[1], leaf, language, spec)


def validate_catalog(root):
    proof_dirs = {p.parent for p in root.glob("*/*/*.lean")}
    manifests = {p.parents[2]: p for p in root.glob("*/*/python/paper/eligibility.json")}
    checked(manifests and proof_dirs <= manifests.keys(), "missing catalog or audited algorithm")
    entries = []
    for leaf, path in sorted(manifests.items()):
        checked(path.resolve() == path, "symlinked eligibility manifest")
        manifest = json.loads(path.read_text())
        validate(leaf, manifest)
        entries.extend(f"{leaf.parent.name}/{leaf.name}/{lang}" for lang in manifest["qualified"])
    return sorted(entries)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    print(json.dumps(validate_catalog(parser.parse_args().root.resolve())))
