"""Replay the prespecified short-gap witnesses using previously unused seed numbers."""

import csv
import hashlib
import random
import runpy
import sys
from pathlib import Path


def main(repo, dest, seed_offset=9001):
    dest.mkdir(parents=True, exist_ok=True)
    primary = repo / "intervals/anchor-mask-counter/python/benchmarks"
    holes = runpy.run_path(str(primary / "interior-holes/generate.py"))
    base = runpy.run_path(str(primary / "generate.py"))
    rows = []
    for rep in range(9):
        block = []
        for fam, n in (
            ("ordinary_alternating", 8192),
            ("ordinary_alternating", 65536),
            ("ordinary_contiguous", 8192),
            ("no_short_empty", 8192),
        ):
            w = 4093 if fam == "no_short_empty" else 65521
            k = rep + seed_offset
            if fam == "no_short_empty":
                keys = base["make"](
                    n, fam, w, 1, random.Random(f"release-audit/{fam}/{k}"), []
                )
            else:
                keys = holes["fixture"](n, k, False, fam == "ordinary_alternating")[0]
            expected = base["oracle"](keys, w, 1)[0]
            if sys.byteorder != "little":
                keys.byteswap()
            data = keys.tobytes()
            path = f"{fam}-{n}-{rep}.u64le"
            (dest / path).write_bytes(data)
            methods = [
                "phase-window",
                "anchor-mask",
                "anchor-scalar",
                "anchor-difference",
                "endpoint-sweep",
                "dense-difference",
            ]
            if n * w <= 2**31:
                methods.append("bitset")
            random.Random(f"release-order/{fam}/{n}").shuffle(methods)
            off = rep % len(methods)
            block.append(
                (
                    fam,
                    n,
                    w,
                    1,
                    rep,
                    path,
                    hashlib.sha256(data).hexdigest(),
                    expected,
                    "|".join(methods[off:] + methods[:off]),
                )
            )
        random.Random(f"release-block/{rep}").shuffle(block)
        rows.extend(block)
    with (dest / "schedule.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("family n w c rep path sha256 expected methods".split())
        w.writerows(rows)


if __name__ == "__main__":
    main(
        Path(sys.argv[1]),
        Path(sys.argv[2]),
        int(sys.argv[3]) if len(sys.argv) > 3 else 9001,
    )
