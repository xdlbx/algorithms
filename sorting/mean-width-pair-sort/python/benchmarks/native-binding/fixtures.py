"""Recover the UCI prefix from the original archive and reproduce the primary study's shuffle."""
import csv
import hashlib
import sys
from array import array
from datetime import date
from decimal import Decimal
from pathlib import Path
from random import Random
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[3] / "exact-slot-sort/python/benchmarks/fixtures/source"
SIZES = (65536, 262144)
FAMILIES = ("trace_seconds", "trace_voltage", "uniform64", "skewed_outliers", "stride_three")
ARCHIVE_SHA = "9f84b46ade8a2d8e1286ec4b2b6c2987a45a755c59f263be3b3b3d10dfbda3ff"
BASE = 0x82ac000000000000

def encode(data):
    keys = array("Q", data)
    assert keys.itemsize == 8
    if sys.byteorder != "little":
        keys.byteswap()
    return keys.tobytes()

def traces(archive):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != ARCHIVE_SHA:
        raise ValueError("unexpected UCI archive")
    seconds, volts, day_cache = [], [], {}
    with ZipFile(archive) as z, z.open("household_power_consumption.txt") as stream:
        names = next(stream).strip().split(b";")
        column = names.index(b"Voltage")
        for row in stream:
            fields = row.split(b";")
            if len(seconds) < max(SIZES):
                d = fields[0]
                if d not in day_cache:
                    day, month, year = map(int, d.split(b"/"))
                    day_cache[d] = (date(year,month,day) - date(1970,1,1)).days*86400
                hour, minute, second = map(int, fields[1].split(b":"))
                seconds.append(day_cache[d] + hour*3600 + minute*60 + second)
            if len(volts) < max(SIZES) and fields[column] not in (b"?", b""):
                cv = Decimal(fields[column].decode("ascii"))*100
                assert cv == int(cv)
                volts.append(int(cv))
            if min(len(seconds),len(volts)) == max(SIZES):
                break
    assert len(seconds) == len(volts) == max(SIZES)
    assert encode(seconds[:65536]) == (SOURCE/"seconds.bin").read_bytes()
    assert encode(volts[:65536]) == (SOURCE/"centivolts.bin").read_bytes()
    return seconds, volts

def build(archive, dest):
    dest.mkdir(parents=True,exist_ok=True)
    seconds, volts = traces(archive)
    with (dest/"manifest.csv").open("w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(("family","n","rep","path","sha256"))
        for n in SIZES:
            for family in FAMILIES:
                for rep in range(6):
                    tag = f"clock/{n}/{rep}" if family=="trace_seconds" else f"algorithms-v1/{n}/{family}/{rep}"
                    rng = Random(int.from_bytes(hashlib.sha256(tag.encode()).digest()[:8], "little"))
                    if family == "uniform64":
                        keys = [rng.getrandbits(64) for _ in range(n)]
                    else:
                        if family=="trace_seconds": keys = seconds[:n]
                        elif family=="trace_voltage": keys = volts[:n]
                        elif family=="stride_three": keys = [BASE+3*i for i in range(n)]
                        else:
                            keys = [BASE+rng.randrange(64) for _ in range(n)]
                            keys[:3] = [0, 2**63-1, 2**64-1]
                        rng.shuffle(keys)
                    raw = encode(keys)
                    filename = f"{family}-{n}-{rep}.u64le"
                    (dest/filename).write_bytes(raw)
                    out.writerow((family,n,rep,filename,hashlib.sha256(raw).hexdigest()))
if __name__=="__main__":
    build(*map(Path,sys.argv[1:]))
