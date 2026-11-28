"""Generate replayable 1,048,576-key inputs and independently check typed order encodings."""
from array import array
import argparse
import csv
from decimal import Decimal
from hashlib import sha256
from math import copysign, isfinite
from pathlib import Path
from random import Random
from struct import Struct
import sys
from zipfile import ZipFile

N = 1 << 20
SIGN = 1 << 63
MASK = (1 << 64)-1
U64 = Struct(">Q")
F64 = Struct(">d")
UCI_HASH = "9f84b46ade8a2d8e1286ec4b2b6c2987a45a755c59f263be3b3b3d10dfbda3ff"
FAMILIES = ("timestamp_ns_strata", "uniform_u64", "unsigned_edges_skew", "signed_i64_deltas",
            "finite_binary64", "ascii8_identifiers", "uci_voltage_centivolts")


def encode_signed(value):
    if not -SIGN <= value < SIGN:
        raise ValueError("signed int64 value out of range")
    return value+SIGN


def decode_signed(key):
    return key-SIGN


def encode_float(value):
    if not isfinite(value):
        raise ValueError("this encoding contract accepts only finite binary64 values")
    bits = U64.unpack(F64.pack(value))[0]
    return bits ^ (MASK if bits & SIGN else SIGN)


def decode_float(key):
    return F64.unpack(U64.pack(key ^ (SIGN if key & SIGN else MASK)))[0]


def encode_id(value):
    if len(value)!=8 or not value.isascii():
        raise ValueError("an eight-byte ASCII identifier is required")
    return int.from_bytes(value, "big")


def load_voltages(archive):
    digest = sha256(archive.read_bytes()).hexdigest()
    if digest != UCI_HASH:
        raise ValueError(f"unexpected UCI archive {digest}")
    out = []
    scanned = 0
    with ZipFile(archive) as z, z.open("household_power_consumption.txt") as src:
        names = src.readline().decode("ascii").strip().split(";")
        column = names.index("Voltage")
        for row in src:
            scanned += 1
            token = row.rstrip().split(b";")[column]
            if token in (b"",b"?"):
                continue
            amount = Decimal(token.decode("ascii"))*100
            assert amount == amount.to_integral_value() and amount >= 0
            out.append(int(amount))
            if len(out)==N:
                break
    assert len(out)==N
    return out,scanned


def build(family,rep,volts):
    seed = int.from_bytes(sha256(f"million-sort-v1/{family}/{rep}".encode()).digest(),"big")
    rng=Random(seed)
    if family=="timestamp_ns_strata":
        width=1<<16
        base=(1_700_000_000_000_000_000//width)*width
        a=[base+i*width+rng.randrange(width) for i in range(N)]
        rng.shuffle(a)
    elif family=="uniform_u64":
        a=[rng.getrandbits(64) for _ in range(N)]
    elif family=="unsigned_edges_skew":
        anchors=(0,1,(1<<32)-1,1<<32,SIGN-1,SIGN,SIGN+1,MASK-1,MASK)
        a=[rng.getrandbits(64) if i%17==0 else rng.choice(anchors) for i in range(N)]
        a[:len(anchors)] = anchors
        rng.shuffle(a)
    elif family=="signed_i64_deltas":
        # Typical small signed deltas, with explicit signed-int64 extremes.
        native=[rng.randint(-(1<<20), 1<<20) for _ in range(N)]
        native[:6]=[-SIGN,-SIGN+1,-1,0,1,SIGN-1]
        rng.shuffle(native)
        a=[encode_signed(x) for x in native]
        assert all(decode_signed(k)==v for k,v in zip(sorted(a),sorted(native)))
    elif family=="finite_binary64":
        native=[]
        while len(native)<N:
            bits=rng.getrandbits(64)
            if ((bits>>52)&2047)!=2047:
                native.append(F64.unpack(U64.pack(bits))[0])
        native[:8]=[-sys.float_info.max,-sys.float_info.min,-5e-324,-0.0,0.0,5e-324,sys.float_info.min,sys.float_info.max]
        rng.shuffle(native)
        a=[encode_float(x) for x in native]
        # Numeric ordering for finite values; order -0 before +0 when numerically equal.
        reference=sorted(native,key=lambda x:(x,copysign(1.0,x)))
        assert all(F64.pack(decode_float(k))==F64.pack(v) for k,v in zip(sorted(a),reference))
    elif family=="ascii8_identifiers":
        native=[f"ID{i:06X}".encode("ascii") for i in range(N)]
        rng.shuffle(native)
        a=[encode_id(x) for x in native]
        assert all(k.to_bytes(8,"big")==v for k,v in zip(sorted(a),sorted(native)))
    else:
        a=volts.copy()
        rng.shuffle(a)
    data=array("Q",a)
    assert len(data)==N and data.itemsize==8
    if sys.byteorder=="big":data.byteswap()
    return data.tobytes()


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--uci",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    volts,scanned=load_voltages(args.uci)
    with (args.output/"manifest.csv").open("w",newline="") as fp:
        out=csv.writer(fp)
        out.writerow(("family","n","rep","path","sha256"))
        for family in FAMILIES:
            for rep in range(4):
                raw=build(family,rep,volts)
                name=f"{family}-{N}-{rep}.u64le"
                (args.output/name).write_bytes(raw)
                out.writerow((family,N,rep,name,sha256(raw).hexdigest()))
            fp.flush()
    print(f"Retained {N} measured voltages from {scanned} archive rows. Generated {len(FAMILIES)*4} inputs.")


if __name__=="__main__":
    main()
