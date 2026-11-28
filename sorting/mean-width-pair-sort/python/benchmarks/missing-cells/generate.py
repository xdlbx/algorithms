"""Generate the three companion workloads and independently audit bucket geometry."""
import argparse
from array import array
from collections import Counter
import csv
import hashlib
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
SORTING = HERE.parents[3]
TRACE = SORTING / "exact-slot-sort/python/benchmarks/fixtures/source/seconds.bin"
TRACE_SHA256 = "89688a70d8155339d98aa3471394846d3faf94ef5084c4c01dcea30996270cc4"
N, G, D = 60_000, 1_000, 60
TOTAL = N + G
FAMILIES = ("uci_seconds_1000_holes", "jitter_1000_holes", "single_distant_outlier")


def serialize(values):
    data = array("Q", values)
    assert data.itemsize == 8
    if sys.byteorder == "big":
        data.byteswap()
    return data.tobytes()


def load_trace():
    raw = TRACE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != TRACE_SHA256:
        raise ValueError("unexpected version of UCI timestamp trace")
    data = array("Q")
    data.frombytes(raw)
    if sys.byteorder == "big":
        data.byteswap()
    prefix = data[:TOTAL]
    assert len(prefix) == TOTAL and all(b-a == D for a,b in zip(prefix,prefix[1:]))
    return prefix


def fresh_rng(family, rep, phase):
    seed = f"mean-width-missing-v1/{family}/{rep}/{phase}".encode()
    return Random(int.from_bytes(hashlib.sha256(seed).digest(), "big"))


def build(family, rep, trace):
    if family == "single_distant_outlier":
        keys = [*range(N-1), N*N+N]
        holes = []
    else:
        holes = sorted(fresh_rng(family,rep,"omissions").sample(range(1,TOTAL-1), G))
        omitted = set(holes)
        if family == "uci_seconds_1000_holes":
            keys = [value for i,value in enumerate(trace) if i not in omitted]
        else:
            origin = (1 << 63) + 41
            rng = fresh_rng(family,rep,"jitter")
            # Triples of consecutive cells use (D-1, random, 0) offsets.
            # Where none of those cells is omitted, their extreme keys are D+1 apart.
            keys = []
            for i in range(TOTAL):
                offset = (D-1, rng.randrange(D), 0)[i % 3]
                if i not in omitted:
                    keys.append(origin + D*i + offset)
    assert len(keys) == N and all(a < b for a,b in zip(keys,keys[1:]))
    low, high = keys[0], keys[-1]
    width = (high-low)//N + 1
    loads = Counter((v-low)//width for v in keys)
    geometry = (low,high,high-low,width,(high-low)//width+1,max(loads.values()),
                sum(v==2 for v in loads.values()),min(b-a for a,b in zip(keys,keys[2:])))
    if holes:
        assert G*D == N and geometry[3] == 61 and geometry[5] == 2
    else:
        assert geometry[5] >= 3
    fresh_rng(family,rep,"shuffle").shuffle(keys)
    hole_hash = hashlib.sha256(serialize(holes)).hexdigest() if holes else ""
    return serialize(keys),geometry,hole_hash


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    trace = load_trace()
    with (args.output/"manifest.csv").open("w",newline="") as manifest, (args.output/"geometry.csv").open("w",newline="") as audit:
        records = csv.writer(manifest)
        records.writerow(("family","n","rep","path","sha256"))
        stats = csv.writer(audit)
        stats.writerow(("family","n","rep","source_holes","source_spacing","omitted_indices_sha256","min","max","span","width",
                        "allocated_bins","max_bucket_load","double_bins","min_two_apart_gap"))
        for family in FAMILIES:
            for rep in range(6):
                data,geometry,hole_hash = build(family,rep,trace)
                name = f"{family}-{N}-{rep}.u64le"
                (args.output/name).write_bytes(data)
                records.writerow((family,N,rep,name,hashlib.sha256(data).hexdigest()))
                stats.writerow((family,N,rep,G if hole_hash else "",D if hole_hash else "",hole_hash,*geometry))


if __name__ == "__main__":
    main()
