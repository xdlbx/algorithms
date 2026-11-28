"""Matched 64-phase witness panels with alternating holes or a trimmed edge."""

import argparse
from array import array
import csv
from hashlib import sha256
from pathlib import Path
from random import Random
import sys

# The primary fixture module owns the independent forbidden-interval union oracle.
from importlib.util import module_from_spec, spec_from_file_location

SPEC = spec_from_file_location(
    "primary_generator", Path(__file__).resolve().parents[1] / "generate.py"
)
primary = module_from_spec(SPEC)
SPEC.loader.exec_module(primary)


def fixture(n, rep, wrapping, fragmented):
    # A separate seed namespace; the four structures share random repeat ranks.
    rng = Random(
        int.from_bytes(
            sha256(f"anchor-holes-holdout-v1/{n}/{rep}".encode()).digest(), "big"
        )
    )
    w = 65521
    base = (((1 << 63) // w) - 8) * w
    anchor = w - rng.randrange(19, 46) if wrapping else rng.randrange(256, w - 256)
    # Consume an equal number of random calls on each geometry before drawing ranks.
    # Separate RNGs ensure matched repeats even if rejection sampling differed above.
    ranks = Random(
        int.from_bytes(
            sha256(f"anchor-holes-ranks-v1/{n}/{rep}".encode()).digest(), "big"
        )
    )
    right = bool(ranks.randrange(2))
    edge = list(range(63, 31, -1) if right else range(32))
    alternating = list(
        range(63 if right else 0, -1 if right else 64, -2 if right else 2)
    )
    offsets = alternating if fragmented else edge
    first = base + (anchor - 1) % w
    keys = array("Q", [first, first + 64])
    for group in range(1, n // 2):
        rank = group - 1 if group <= 32 else ranks.randrange(32)
        forbidden = (anchor + offsets[rank]) % w
        x = base + 5 * group * w + forbidden
        keys.extend((x, x + w - 1))
    assert len(keys) == n and all(x <= y for x, y in zip(keys, keys[1:]))
    assert len(set(offsets)) == 32
    return keys, w, anchor, ",".join(map(str, sorted(offsets)))


def main(directory):
    directory.mkdir(parents=True, exist_ok=True)
    fields = (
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
        "anchor_start",
        "relative_forbidden_positions",
        "distinct_forbidden_positions",
        "hole_windows",
    )
    with (directory / "manifest.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(fields)
        for n in (8192, 65536):
            for wrapping in (False, True):
                for fragmented in (False, True):
                    family = ("wrap" if wrapping else "ordinary") + (
                        "_alternating" if fragmented else "_contiguous"
                    )
                    for rep in range(6):
                        data, w, anchor, offsets = fixture(n, rep, wrapping, fragmented)
                        geometry = primary.oracle(data, w, 1)
                        assert geometry == (32, 0, 64, n // 2)
                        if sys.byteorder != "little":
                            data.byteswap()
                        raw = data.tobytes()
                        name = f"{family}-{n}-{rep}.u64le"
                        (directory / name).write_bytes(raw)
                        writer.writerow(
                            (
                                family,
                                n,
                                w,
                                1,
                                rep,
                                name,
                                sha256(raw).hexdigest(),
                                *geometry,
                                anchor,
                                offsets,
                                32,
                                n // 2 - 1,
                            )
                        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    main(parser.parse_args().directory)
