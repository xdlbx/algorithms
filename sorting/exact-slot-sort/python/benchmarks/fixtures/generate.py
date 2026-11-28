"""Generate shared little-endian unsigned 64-bit workloads; keep rep 0 for warm-up."""
from array import array
import csv
import hashlib
import os
from pathlib import Path
from random import Random
import sys

ROOT = Path(__file__).resolve().parent
DEST = ROOT / "generated"
DEST.mkdir(exist_ok=True)
BASE = 0x82ac000000000000
MASK = 2**64 - 1
WIDTH = 2**16
FAMILIES = ("aligned_jitter", "half_shift", "nondyadic_jitter", "nondyadic_triple", "one_late",
    "two_late", "many_pairs", "one_triple", "uniform64", "low_cardinality", "sorted",
    "reverse", "nearly_sorted", "dense", "stride_three", "skewed_outliers",
    "trace_minutes", "trace_seconds", "trace_voltage")
LARGE = ("aligned_jitter", "half_shift", "nondyadic_jitter", "nondyadic_triple", "uniform64", "low_cardinality")
def raw_values(name):
    a=array("Q");a.frombytes((ROOT/"source"/(name+".bin")).read_bytes())
    if sys.byteorder!="little":a.byteswap()
    return a.tolist()
CLOCK=raw_values("seconds")
VOLT=raw_values("centivolts")
def make(n, fam, rep):
    key = f"algorithms-v1/{n}/{fam}/{rep}".encode()
    rng=Random(int.from_bytes(hashlib.sha256(key).digest()[:8],"little"))
    if fam in ("trace_minutes","trace_seconds","trace_voltage"):
        data=VOLT[:n] if fam=="trace_voltage" else CLOCK[:n]
        if fam=="trace_minutes": data=[x//60 for x in data]
        if fam!="trace_voltage":rng=Random(int.from_bytes(hashlib.sha256(f"clock/{n}/{rep}".encode()).digest()[:8],"little"))
    elif fam=="uniform64": return [rng.getrandbits(64) for _ in range(n)]
    elif fam=="low_cardinality":return [BASE+rng.randrange(max(4,n//128)) for _ in range(n)]
    elif fam=="dense":data=[BASE+i for i in range(n)]
    elif fam=="stride_three":data=[BASE+3*i for i in range(n)]
    elif fam=="skewed_outliers":
        data=[BASE+rng.randrange(64) for _ in range(n)];data[:3]=[0,2**63-1,MASK]
    elif fam in ("nondyadic_jitter","nondyadic_triple"):
        d=7501 if fam=="nondyadic_jitter" else 5
        origin=(BASE//40)*40+5 if d==5 else BASE+237
        data=[origin+i*d+rng.randrange(d) for i in range(n)]
        if d==5:data[:3]=[origin+3,origin+5,origin+10]
    else:
        offset=WIDTH//2 if fam=="half_shift" else 0
        data=[BASE+i*WIDTH+offset+rng.randrange(WIDTH) for i in range(n)]
        if fam=="sorted":return data
        if fam=="reverse":return data[::-1]
        if fam=="nearly_sorted":
            for _ in range(n//100):
                j=rng.randrange(n-1);data[j],data[j+1]=data[j+1],data[j]
            return data
        if fam=="many_pairs":
            for i in range(2,n-2,4):data[i+1]=data[i]^1
        if fam=="one_triple":
            data[3]=data[2]^1;data[4]=data[2]^2
        if fam in ("one_late","two_late"):
            count=1 if fam=="one_late" else 2
            late=[data[2+j]^1 for j in range(count)]
            del data[2+count:2+count*2]
            rng.shuffle(data)
            return data+late
    rng.shuffle(data)
    return data

manifest=DEST/"manifest.tmp"
with manifest.open("w",newline="") as f:
    out=csv.writer(f);out.writerow(("family","n","rep","path","sha256"))
    for n in (4096,65536,262144):
        for family in (FAMILIES if n<262144 else LARGE):
            for rep in range(6):
                a=array("Q",make(n,family,rep))
                assert a.itemsize==8 and len(a)==n
                if sys.byteorder!="little":a.byteswap()
                raw=a.tobytes()
                name=f"{family}-{n}-{rep}.u64le"
                (DEST/name).write_bytes(raw)
                out.writerow((family,n,rep,name,hashlib.sha256(raw).hexdigest()))
os.replace(manifest,DEST/"manifest.csv")
print("Wrote",len(FAMILIES)*2*6+len(LARGE)*6,"shared inputs")
