"""Build matched unsigned word inputs from a checksum-pinned UCI archive."""

from array import array
import argparse
import csv
from datetime import datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from random import Random
import sys
from zipfile import ZipFile

MASK = 2**64 - 1
UCI_DIGEST = "9f84b46ade8a2d8e1286ec4b2b6c2987a45a755c59f263be3b3b3d10dfbda3ff"
SIZES = (65536, 262144)
FAMILIES = (
    "trace_seconds",
    "trace_voltage",
    "dense",
    "nondyadic_strata",
    "uniform64",
    "near_max",
    "fullspan_strata",
)


def trace(archive):
    if sha256(archive.read_bytes()).hexdigest() != UCI_DIGEST:
        raise ValueError("unexpected archive SHA-256")
    sec, volt = [], []
    with ZipFile(archive) as z, z.open("household_power_consumption.txt") as rows:
        vi = next(rows).decode("ascii").strip().split(";").index("Voltage")
        for line in rows:
            fields = line.decode("ascii").strip().split(";")
            if len(sec) < max(SIZES):
                t = datetime.strptime(" ".join(fields[:2]), "%d/%m/%Y %H:%M:%S")
                sec.append((t - datetime(1970, 1, 1)) // timedelta(seconds=1))
            if len(volt) < max(SIZES) and fields[vi] not in ("", "?"):
                v = 100 * Decimal(fields[vi])
                if v != int(v):
                    raise ValueError("fractional centivolt")
                volt.append(int(v))
            if len(sec) == len(volt) == max(SIZES):
                break
    if len(sec) != max(SIZES) or len(volt) != max(SIZES):
        raise ValueError("incomplete trace")
    return sec, volt


def generate(family, n, rep, sec, volts):
    rng = Random(
        int.from_bytes(
            sha256(f"compiler-study/v1/{family}/{n}/{rep}".encode()).digest(), "big"
        )
    )
    if family == "trace_seconds":
        data = sec[:n]
    elif family == "trace_voltage":
        data = volts[:n]
    elif family == "dense":
        data = list(range(n))
    elif family == "uniform64":
        return [rng.getrandbits(64) for _ in range(n)]
    else:
        w, base = {
            "nondyadic_strata": (7501, 1324567),
            "near_max": (63, MASK - 63 * n + 1),
            "fullspan_strata": ((1 << 64) // n - 997, 0),
        }[family]
        data = [base + i * w + rng.randrange(w) for i in range(n)]
    rng.shuffle(data)
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("uci", type=Path)
    ap.add_argument("out", type=Path)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    sec, volts = trace(args.uci)
    with (args.out / "manifest.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("family", "n", "rep", "path", "sha256"))
        for n in SIZES:
            for family in FAMILIES:
                for rep in range(9):
                    a = array("Q", generate(family, n, rep, sec, volts))
                    assert a.itemsize == 8 and len(a) == n
                    if sys.byteorder == "big":
                        a.byteswap()
                    raw = a.tobytes()
                    name = f"{family}-{n}-{rep}.u64le"
                    (args.out / name).write_bytes(raw)
                    writer.writerow((family, n, rep, name, sha256(raw).hexdigest()))


if __name__ == "__main__":
    main()
