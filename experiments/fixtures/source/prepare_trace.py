"""Derive 65,536 timestamp keys and 65,536 observed voltage keys from UCI."""
from datetime import datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import struct
import sys
from zipfile import ZipFile

SOURCE_SHA = "9f84b46ade8a2d8e1286ec4b2b6c2987a45a755c59f263be3b3b3d10dfbda3ff"
N = 65536
src, outdir = map(Path, sys.argv[1:])
if sha256(src.read_bytes()).hexdigest() != SOURCE_SHA:
    raise ValueError("Unexpected source archive")
seconds, centivolts = [], []
with ZipFile(src) as archive, archive.open("household_power_consumption.txt") as rows:
    columns = next(rows).decode("ascii").strip().split(";")
    vi = columns.index("Voltage")
    for lineno, row in enumerate(rows, 1):
        fields = row.decode("ascii").split(";")
        if len(seconds) < N:
            stamp = datetime.strptime(" ".join(fields[:2]), "%d/%m/%Y %H:%M:%S")
            seconds.append((stamp - datetime(1970, 1, 1)) // timedelta(seconds=1))
        if len(centivolts) < N and fields[vi] not in ("", "?"):
            cv = Decimal(fields[vi]) * 100
            if cv != int(cv):
                raise ValueError("Voltage has a sub-centivolt component")
            centivolts.append(int(cv))
        if len(seconds) == len(centivolts) == N:
            break
if len(seconds) != N or len(centivolts) != N or any(b-a != 60 for a,b in zip(seconds,seconds[1:])) or seconds[0] % 60:
    raise ValueError("Prefix has unexpected length or cadence")
for name, keys in (("seconds",seconds),("centivolts",centivolts)):
    out = outdir / (name + ".bin")
    out.write_bytes(struct.pack(f"<{N}Q", *keys))
    print(f"{name}: {N} keys; {len(set(keys))} distinct; min={min(keys)} max={max(keys)}; sha256={sha256(out.read_bytes()).hexdigest()}")
print(f"Read {lineno} data rows")
