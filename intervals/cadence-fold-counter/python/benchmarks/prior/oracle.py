"""Write exact answers in a separate table using physical-bin enumeration and a residue-event sweep."""

import argparse
import csv
from collections import Counter
from hashlib import sha256
from pathlib import Path
import struct


def direct(xs, w, c):
    valid = 0
    for p in range(w):
        current = None
        count = 0
        for x in xs:
            cell = (x - p) // w
            if cell == current:
                count += 1
                if count > c:
                    break
            else:
                current = cell
                count = 1
        else:
            valid += 1
    return valid


def swept(xs, w, c):
    # At p=0 key x occupies x//w; advancing p at x%w+1 carries to the preceding bin.
    occupied = Counter()
    groups = {}
    for x in xs:
        quotient, remainder = divmod(x, w)
        occupied[quotient] += 1
        groups.setdefault(remainder + 1, []).append(quotient)
    overflow = sum(number > c for number in occupied.values())
    start = 0
    valid = 0
    for tick, changes in sorted(groups.items()):
        if overflow == 0:
            valid += tick - start
        for k in changes:
            if occupied[k] == c + 1:
                overflow -= 1
            occupied[k] -= 1
            if occupied[k - 1] == c:
                overflow += 1
            occupied[k - 1] += 1
        start = tick
    return valid + (w - start if overflow == 0 else 0)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("answers", type=Path)
    a = p.parse_args()
    with a.manifest.open() as f:
        rows = list(csv.DictReader(f))
    with a.answers.open("w", newline="") as f:
        wr = csv.writer(f, lineterminator="\n")
        wr.writerow("source,stage,id,n,w,c,expected".split(","))
        for r in rows:
            raw = (a.manifest.parent / r["path"]).read_bytes()
            if sha256(raw).hexdigest() != r["sha256"]:
                raise ValueError(r["path"])
            xs = struct.unpack(f"<{int(r['n'])}Q", raw)
            n, w, c = (int(r[k]) for k in ("n", "w", "c"))
            estimates = (direct(xs, w, c), swept(xs, w, c))
            if estimates[0] != estimates[1]:
                raise ValueError(r["id"])
            wr.writerow(
                [r[key] for key in ["source", "stage", "id", "n", "w", "c"]]
                + [estimates[0]]
            )
    print(f"{len(rows)} separate oracle rows agreed. Answers sealed in the output.")


if __name__ == "__main__":
    main()
