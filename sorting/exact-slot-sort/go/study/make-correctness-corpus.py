"""Write the shared little-endian corpus and independent exact sequence/route answers."""
import argparse
from array import array
import csv
from hashlib import sha256
from itertools import chain, permutations, product
from pathlib import Path
from random import Random
import struct
import sys

TOP = 2**64 - 1
HIGH = 2**63
ROUTES = ("trivial", "placed", "range_fallback", "collision_fallback", "repaired", "pairs")
METHODS = ("exact-slot-sort", "one-spill-sort", "twin-bucket-sort", "any-spacing-pair-sort", "mean-width-pair-sort")
SHAPES = ("ascending", "descending", "all_equal", "duplicate_skew", "extrema_alternating",
          "organ_pipe", "nearly_sorted", "random_uint64", "dyadic_strata", "translated_strata",
          "one_late", "two_late", "triple_collision", "single_outlier")
MAGIC = b"SRTQA001"


def reference(keys):
    """Stable least-significant-byte distribution in eight independent passes."""
    sequence = list(keys)
    for shift in range(0,64,8):
        buckets = [[] for _ in range(256)]
        for x in sequence:
            buckets[(x >> shift) & 255].append(x)
        sequence = list(chain.from_iterable(buckets))
    return sequence


def run_counts(sorted_keys, width, origin):
    """Count duplicate ranks and maximum multiplicity via adjacent sorted ranks."""
    last = None
    duplicate = load = max_load = 0
    for x in sorted_keys:
        cell = (x-origin)//width
        if cell == last:
            load += 1
            duplicate += 1
        else:
            last,load=cell,1
        if load>max_load:
            max_load=load
    return duplicate,max_load


def route_oracle(xs):
    n=len(xs)
    if n<2:
        return (0,)*5
    lo, hi=xs[0], xs[-1]
    mean=(hi-lo)//n
    dyadic=2**mean.bit_length()
    lower=2**((mean+1).bit_length()-1)
    extra,load=run_counts(xs,dyadic,0)
    if hi//dyadic-lo//dyadic!=n-1:
        strict=spill=2
    else:
        strict=1 if extra==0 else 3
        spill=1 if extra==0 else 4 if extra==1 else 3
    def pair(stats):
        extra,load=stats
        return 3 if load>2 else 5 if extra else 1
    return (strict,spill,pair((extra,load)),pair(run_counts(xs,lower,0)),pair(run_counts(xs,mean+1,lo)))


def make(shape,n):
    rng=Random(int.from_bytes(sha256(f"sort-correctness-v1/{shape}/{n}".encode()).digest(),"big"))
    if shape=="ascending":return list(range(n))
    if shape=="descending":return list(reversed(range(n)))
    if shape=="all_equal":return [TOP]*n
    if shape=="duplicate_skew":
        return [rng.choice((0,1,HIGH-1,HIGH,HIGH+1,TOP-1,TOP)) if i%17 else rng.getrandbits(64) for i in range(n)]
    if shape=="extrema_alternating":return [(0,TOP,HIGH-1,HIGH)[i%4] for i in range(n)]
    if shape=="organ_pipe":return [min(i,n-1-i) for i in range(n)]
    if shape=="random_uint64":return [rng.getrandbits(64) for _ in range(n)]
    if shape=="single_outlier":
        keys=list(range(n))
        if keys:keys[-1]=TOP
    else:
        w=751 if shape=="translated_strata" else 4096
        origin=(HIGH+179) if shape=="translated_strata" else HIGH
        keys=[origin+i*w+rng.randrange(w) for i in range(n)]
        if shape=="nearly_sorted":
            for _ in range(max(1,n//100) if n>1 else 0):
                j=rng.randrange(n-1);keys[j],keys[j+1]=keys[j+1],keys[j]
            return keys
        if shape in ("one_late","two_late") and n>=9:
            count=1 if shape=="one_late" else 2
            extras=[keys[2+j]^1 for j in range(count)]
            del keys[2+count:2+2*count]
            rng.shuffle(keys)
            return keys+extras
        if shape=="triple_collision" and n>=6:
            keys[3:5]=[keys[2],keys[2]^1]
    rng.shuffle(keys)
    return keys


def cases(source):
    for name,alphabet,maximum in (("exhaustive_small",(0,1,3,7),6),
                                   ("exhaustive_unsigned",(0,HIGH-1,HIGH,TOP),5)):
        for k in range(maximum+1):
            for values in product(alphabet,repeat=k):
                yield name,values
    for values in permutations((0,2,3,17,100,HIGH,TOP)):
        yield "all_seven_key_permutations",values
    sizes=sorted({0,1,2,3,5,6,10,100,1000,10000} | {2**k+d for k in range(1,17) for d in (-1,0,1)})
    for n in sizes:
        for family in SHAPES:
            yield "boundary_"+family,make(family,n)
    for n in (257,4096,65536):
        for name in ("seconds","centivolts"):
            raw=(source/(name+".bin")).read_bytes()
            a=array("Q");a.frombytes(raw[:8*n])
            if sys.byteorder=="big":a.byteswap()
            if len(a)!=n:raise ValueError(name)
            rng=Random(int.from_bytes(sha256(f"sort-correctness-v1/uci/{name}/{n}".encode()).digest(),"big"))
            shuffled=list(a);rng.shuffle(shuffled)
            yield "uci_"+name+"_shuffled",shuffled
            yield "uci_"+name+"_chronological",a
    for family in ("random_uint64","duplicate_skew","dyadic_strata","one_late","two_late","single_outlier"):
        yield "million_"+family,make(family,2**20)


def words(xs):
    a=array("Q",xs)
    assert a.itemsize==8
    if sys.byteorder=="big":a.byteswap()
    return a.tobytes()


def main(repo,dest):
    dest.mkdir(parents=True,exist_ok=True)
    source=repo/"sorting/exact-slot-sort/python/benchmarks/fixtures/source"
    with (dest/"corpus.bin").open("wb") as data,(dest/"manifest.csv").open("w",newline="") as index:
        out=csv.writer(index,lineterminator="\n")
        out.writerow(("case","family","n","input_sha256","sorted_sha256",*METHODS))
        data.write(MAGIC)
        for ordinal,(family,values) in enumerate(cases(source)):
            answer=reference(values)
            if answer!=sorted(values):
                raise ValueError(f"independent reference mismatch on {ordinal}")
            labels=route_oracle(answer)
            raw,expected=words(values),words(answer)
            data.write(struct.pack("<I5B",len(values),*labels))
            data.write(raw);data.write(expected)
            out.writerow((ordinal,family,len(values),sha256(raw).hexdigest(),sha256(expected).hexdigest(),
                          *(ROUTES[i] for i in labels)))


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("repo",type=Path);p.add_argument("dest",type=Path)
    a=p.parse_args();main(a.repo,a.dest)
