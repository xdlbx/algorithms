"""Paired sorted uint64 phase workloads. The reference uses the union of forbidden intervals."""

from array import array
import argparse
import csv
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from random import Random
import sys
from zipfile import ZipFile

NMAX = 1 << 20
UCI_SHA = "9f84b46ade8a2d8e1286ec4b2b6c2987a45a755c59f263be3b3b3d10dfbda3ff"
CASES = {
    "early_ordinary": (65521, 1),
    "early_wrap": (2**32 + 15, 1),
    "late_wrap": (65521, 2),
    "singleton_anchor": (65521, 1),
    "broad_shared": (65521, 1),
    "no_short_empty": (4093, 1),
    "distributed_exclusions": (2**32 + 15, 2),
    "tiny_width": (32, 2),
    "duplicate_cluster": (257, 2),
    "n_le_c": (65521, None),
    "trace_clock_clear": (120, 2),
    "trace_clock_overbooked": (61, 1),
}
LARGE = ("early_wrap", "late_wrap", "no_short_empty", "trace_clock_clear")


def real_clock(path):
    if sha256(path.read_bytes()).hexdigest() != UCI_SHA:
        raise ValueError("incorrect UCI archive")
    result = array("Q")
    epoch = datetime(1970, 1, 1)
    with ZipFile(path) as z, z.open("household_power_consumption.txt") as src:
        src.readline()
        for row in src:
            date, time, _ = row.split(b";", 2)
            day, month, year = (int(x) for x in date.split(b"/"))
            hour, minute, second = (int(x) for x in time.split(b":"))
            delta = datetime(year, month, day, hour, minute, second) - epoch
            result.append(delta.days * 86400 + delta.seconds)
            if len(result) == NMAX + 65536:
                break
    assert len(result) == NMAX + 65536 and all(
        b - a == 60 for a, b in zip(result, result[1:])
    )
    return result


def make(n, name, w, c, rng, clock):
    if name.startswith("trace_"):
        pos = rng.randrange(len(clock) - n + 1)
        return clock[pos : pos + n]
    if name == "n_le_c":
        return array("Q", (n * i for i in range(n)))
    groups = (n + c) // (c + 1)
    result = array("Q")
    # Keep every derived uint64 inside the domain; some inputs cross the signed boundary.
    start = ((1 << 63) // w - 8) * w
    jitter = rng.randrange(8, 32)
    last_full = (n // (c + 1)) - 1
    for j in range(groups):
        base = start + (5 * j) * w
        # An exclusion [a,b] means allowed window b+1 .. a-1 wrapping past zero.
        if name == "duplicate_cluster" and j == 0:
            x = y = base + jitter
        elif name == "no_short_empty":
            if j < 2:
                x = base + (97 if j == 0 else 1100) + jitter
                y = x + 100
            else:
                x, y = base, base + w + 1
        elif name == "broad_shared":
            x = base + rng.randrange(1, w // 4)
            y = base + rng.randrange(3 * w // 4, w)
        elif name == "early_ordinary" and j == 0:
            x = base + 1040 + jitter
            y = x + 24
        elif name == "early_wrap" and j == 0:
            x = base + w - 5
            y = x + 8
        elif name == "late_wrap" and j == last_full:
            x = base + w - 5
            y = x + 8
        elif name == "singleton_anchor" and j == 0:
            x = base + 16
            y = x + 1
        else:
            if name == "late_wrap" and j == 0:
                a, b = 2, w // 5
            elif name == "tiny_width":
                a = rng.randrange(3, 17)
                b = rng.randrange(a, 27)
            elif name == "distributed_exclusions":
                a = rng.randrange(1, w - 80)
                b = min(w - 2, a + rng.randrange(64, w // 2))
            else:
                a = rng.randrange(w // 8, w // 2)
                b = rng.randrange(w // 2 + 1, 7 * w // 8)
            x = base + b
            y = x + w - (b - a + 1)
        result.extend(x + (y - x) * i // c for i in range(c + 1))
    del result[n:]
    return result


def oracle(data, w, c):
    exclusions = []
    first = -1
    length = 0
    restricting = 0
    for i in range(len(data) - c):
        x, y = data[i], data[i + c]
        d = y - x
        if d >= w:
            continue
        restricting += 1
        if first == -1 and d <= 64:
            first, length = i, d
        if d == 0:
            return 0, first, length, restricting
        a, b = y % w + 1, x % w + 1
        if a < b:
            exclusions.append((a, b))
        else:
            if a < w:
                exclusions.append((a, w))
            exclusions.append((0, b))
    exclusions.sort()
    end = covered = 0
    for a, b in exclusions:
        if b > end:
            covered += b - max(a, end)
            end = b
    return w - covered, first, length, restricting


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--uci", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    clock = real_clock(args.uci)
    with (args.output / "manifest.csv").open("w", newline="") as mf:
        out = csv.writer(mf, lineterminator="\n")
        out.writerow(
            (
                "family",
                "n",
                "w",
                "c",
                "rep",
                "path",
                "sha256",
                "expected",
                "first_short_index",
                "first_short_length",
                "restricting_windows_scanned_by_oracle",
            )
        )
        for n in (1024, 8192, NMAX):
            for name in (LARGE if n == NMAX else CASES):
                w, c = CASES[name]
                c = n if c is None else c
                for rep in range(6):
                    seed = int.from_bytes(
                        sha256(
                            f"anchor-mask-corpus-v1/{name}/{n}/{rep}".encode()
                        ).digest(),
                        "big",
                    )
                    keys = make(n, name, w, c, Random(seed), clock)
                    assert len(keys) == n and all(
                        a <= b for a, b in zip(keys, keys[1:])
                    )
                    geometry = oracle(keys, w, c)
                    want, first, d, _ = geometry
                    if name == "early_wrap":
                        assert want == 8 and first == 0
                    if name == "late_wrap":
                        assert want == 6 and first >= n - 5
                    if name == "early_ordinary":
                        assert want == 24 and first == 0
                    if name == "singleton_anchor":
                        assert want == 1
                    if name in ("no_short_empty", "duplicate_cluster"):
                        assert want == 0
                    if name == "trace_clock_clear" or name == "n_le_c":
                        assert want == w
                    if sys.byteorder == "big":
                        keys.byteswap()
                    raw = keys.tobytes()
                    file = f"{name}-{n}-{rep}.u64le"
                    (args.output / file).write_bytes(raw)
                    out.writerow(
                        (name, n, w, c, rep, file, sha256(raw).hexdigest(), *geometry)
                    )
                mf.flush()
    print("Generated 168 fixtures in 28 family/size cells.")


if __name__ == "__main__":
    main()
