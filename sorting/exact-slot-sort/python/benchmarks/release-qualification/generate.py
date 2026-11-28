"""Predeclared focused confirmation with new random permutations/residuals and no retuning."""
import argparse
from array import array
import csv
from hashlib import sha256
from pathlib import Path
from random import Random
import sys

BASE=0x82ac000000000000
FAMILIES=('aligned_jitter','fullspan_strata','one_late','two_late','nondyadic_triple',
          'trace_seconds','trace_minutes','stride_three','uniform64')
SIZES=(4096,65536)

def generate(name,n,rep,clock):
    rng=Random(int.from_bytes(sha256(f'sorting-release-confirmation/2026-11-27/v1/{name}/{n}/{rep}'.encode()).digest(),'big'))
    if name=='uniform64':
        return [rng.getrandbits(64) for _ in range(n)]
    if name in ('trace_minutes','trace_seconds'):
        keys=list(clock[:n])
        if name=='trace_minutes': keys=[x//60 for x in keys]
    elif name=='stride_three':
        keys=[BASE+3*i for i in range(n)]
    elif name=='nondyadic_triple':
        origin=BASE//40*40+5
        keys=[origin+5*i+rng.randrange(5) for i in range(n)]
        keys[:3]=[origin+3,origin+5,origin+10]
    else:
        spacing=(2**64//n-997) if name=='fullspan_strata' else 2**16
        origin=0 if name=='fullspan_strata' else BASE
        keys=[origin+i*spacing+rng.randrange(spacing) for i in range(n)]
        if name in ('one_late','two_late'):
            k=1 if name=='one_late' else 2
            extras=[keys[2+j]^1 for j in range(k)]
            del keys[2+k:2+2*k]
            rng.shuffle(keys)
            return keys+extras
    rng.shuffle(keys)
    return keys

def main(repo,dest):
    dest.mkdir(parents=True,exist_ok=True)
    clock=array('Q')
    clock.frombytes((repo/'sorting/exact-slot-sort/python/benchmarks/fixtures/source/seconds.bin').read_bytes())
    if sys.byteorder!='little':clock.byteswap()
    with (dest/'manifest.csv').open('w',newline='') as f:
        out=csv.writer(f,lineterminator='\n');out.writerow(('family','n','rep','path','sha256'))
        for n in SIZES:
            for family in FAMILIES:
                for rep in range(10):
                    values=array('Q',generate(family,n,rep,clock))
                    assert len(values)==n
                    if sys.byteorder!='little': values.byteswap()
                    raw=values.tobytes();path=f'{family}-{n}-{rep}.u64le'
                    (dest/path).write_bytes(raw);out.writerow((family,n,rep,path,sha256(raw).hexdigest()))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('repo',type=Path);ap.add_argument('dest',type=Path)
    a=ap.parse_args();main(a.repo,a.dest)
