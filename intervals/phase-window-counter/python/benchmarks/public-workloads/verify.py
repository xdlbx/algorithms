"""Check measured calls against raw monthly data independently of the benchmark's phase-by-phase oracle."""

from collections import Counter
import csv
import hashlib
import struct
from pathlib import Path
import argparse
from fixtures import HERE, METHODS, N, SETTINGS


def occupancy_sweep(xs, w, c):
    # At phase zero x is in floor(x/w). At p=x%w+1 it moves down one bin.
    # Tied boundary changes must be applied together before counting phases.
    occupied = Counter(x // w for x in xs)
    changes = {}
    for x in xs:
        changes.setdefault(x % w + 1, []).append(x // w)
    overflow = sum(amount > c for amount in occupied.values())
    start = 0
    valid = 0
    for phase, bins in sorted(changes.items()):
        if overflow == 0:
            valid += phase - start
        for b in bins:
            if occupied[b] == c + 1:
                overflow -= 1
            occupied[b] -= 1
            if occupied[b - 1] == c:
                overflow += 1
            occupied[b - 1] += 1
        start = phase
    return valid + (w - start if overflow == 0 else 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("results", type=Path)
    ap.add_argument("--pilot", action="store_true")
    args = ap.parse_args()
    methods = METHODS[:9] if args.pilot else METHODS
    datasets = {
        (r["source"], r["panel"], int(r["rep"])): list(
            map(int, r["event_seconds"].split())
        )
        for r in csv.DictReader((HERE / "sampled-seconds.csv").open())
    }
    answers = {}
    hashes = {}
    rows = []
    for (src, panel, rep), xs in sorted(datasets.items()):
        assert len(xs) == N and sorted(xs) == xs
        digest = hashlib.sha256(struct.pack(f"<{N}Q", *xs)).hexdigest()
        for w, c in SETTINGS[src]:
            family = f"{src}_{w}_{c}"
            ans = occupancy_sweep(xs, w, c)
            answers[panel, family, rep] = ans
            hashes[panel, family, rep] = digest
            rows.append([src, panel, rep, N, w, c, digest, ans])
    for lang in ["python", "java", "rust", "ruby", "go"]:
        for stage in ["discovery", "confirmation"]:
            seen = set()
            for r in csv.DictReader((args.results / f"{lang}-{stage}.csv").open()):
                rep = int(r["rep"])
                if rep == 0:
                    continue
                key = (stage, r["family"], rep)
                assert (
                    int(r["result"]) == answers[key]
                    and int(r["calls"]) > 0
                    and int(r["elapsed_ns"]) > 0
                )
                if "sha256" in r:
                    assert r["sha256"] == hashes[key]
                k = (r["family"], rep, r["method"])
                assert k not in seen and r["method"] in methods
                seen.add(k)
            assert len(seen) == 8 * 6 * len(methods)
    with (args.results / "validated-inputs.csv").open("w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow("source,panel,rep,n,w,c,sha256,expected".split(","))
        out.writerows(rows)
    print(
        f"{len(rows)} physical-bin event sweeps checked {len(rows)*len(methods)*5} timed batches"
    )


if __name__ == "__main__":
    main()
