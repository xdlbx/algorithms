"""Portable serializers and integrity checks for the .NET study fixtures."""
from array import array
import csv
import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LEAF = HERE.parents[2]
WORKLOADS = LEAF / "python/benchmarks/public-workloads"


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def rows(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def table(path, fields, records):
    with path.open("w", newline="", encoding="utf-8") as stream:
        w = csv.DictWriter(stream, fieldnames=fields.split(), lineterminator="\n")
        w.writeheader()
        w.writerows(records)


def load_words(path, bits):
    a = array({32: "I", 64: "Q"}[bits])
    if a.itemsize * 8 != bits or path.stat().st_size % a.itemsize:
        raise ValueError(f"unexpected integer representation for {path}")
    with path.open("rb") as stream:
        a.fromfile(stream, path.stat().st_size // a.itemsize)
    if sys.byteorder != "little":
        a.byteswap()
    return a


def save_words(path, words):
    a = array("Q", words)
    if a.itemsize != 8:
        raise ValueError("requires an eight-byte unsigned long long")
    if sys.byteorder != "little":
        a.byteswap()
    with path.open("wb") as stream:
        a.tofile(stream)


def slot_route(values):
    n = len(values)
    if n < 2:
        return "trivial", None
    lo, hi = min(values), max(values)
    shift = ((hi - lo) // n).bit_length()
    first = lo >> shift
    if (hi >> shift) - first != n - 1:
        return "range_fallback", None
    seen = bytearray(n)
    for position, key in enumerate(values):
        slot = (key >> shift) - first
        if seen[slot]:
            return "collision_fallback", position
        seen[slot] = 1
    return "placed", None


def key_files(out, ident):
    return tuple(out / "keys" / (ident + suffix) for suffix in (".u64le", ".sorted.u64le"))


def key_record(out, ident, suite, stage, n, purpose, route):
    raw, expected = key_files(out, ident)
    if any(f.stat().st_size != 8*n for f in (raw, expected)):
        raise ValueError(f"length mismatch: {ident}")
    return dict(id=ident, suite=suite, stage=stage, n=n, input=raw.relative_to(out),
                expected=expected.relative_to(out), input_sha256=sha(raw),
                expected_sha256=sha(expected), purpose=purpose, expected_route=route)
