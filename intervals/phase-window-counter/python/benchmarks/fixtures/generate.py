"""Sorted uint64 workloads for phase counting, version 1."""
from array import array
import csv
import hashlib
from pathlib import Path
import random
import sys
import os

here=Path(__file__).resolve().parent
out=here/'generated';out.mkdir(exist_ok=True)
clock=array('Q');clock.frombytes((here.parents[4]/'sorting/exact-slot-sort/python/benchmarks/fixtures/source/seconds.bin').read_bytes())
if sys.byteorder!='little':clock.byteswap()
cases = {
    'wide_gaps': (65521,2),
    'shared_window': (65521,1),
    'sparse_exclusions': (2**32+15,1),
    'dense_exclusions': (65521,2),
    'tiny_width': (32,2),
    'disjoint_windows': (257,1),
    'duplicate_cluster': (257,2),
    'mixed_arcs': (257,2),
    'trace_clock': (128,2),
    'trillion_width': (2**40+87,2),
}
def make(f,n,w,c,rep):
    seed=int.from_bytes(hashlib.sha256(f'phase-v1/{f}/{n}/{rep}'.encode()).digest()[:8],'little')
    rng=random.Random(seed)
    if f=='trace_clock':
        start=rng.randrange(len(clock)-n+1)
        return list(clock[start:start+n])
    if f=='wide_gaps':
        start=rng.randrange(w)
        return [start+(w+2)*i for i in range(n)]
    keys=[]
    for j in range((n+c)//(c+1)):
        base=(j*6+2)*w
        if f=='duplicate_cluster' and j==0:
            x=y=base+10
        elif f=='sparse_exclusions' and j%32:
            x=base+rng.randrange(w);y=x+(c+1)*w
        elif f in ('shared_window','disjoint_windows') or (f=='mixed_arcs' and j%5==0):
            left=rng.randrange(max(1,w//4));right=rng.randrange(3*w//4,w)
            if f=='disjoint_windows' and j<2:
                left,right=(1,4) if j==0 else (w-6,w-2)
            x,y=base+left,base+right
        else:
            low=rng.randrange(1,w-2)
            length=rng.randrange(1,min(w-1-low,max(2,w//(100 if f!='tiny_width' else 6)))+1)
            high=low+length-1
            x=base+high;y=x+w-length
        keys.extend(x+(y-x)*i//c for i in range(c+1))
    return keys[:n]
with (out/'manifest.tmp').open('w',newline='') as fp:
    wr=csv.writer(fp);wr.writerow(('family','n','w','c','rep','path','sha256'))
    for n in (1024,8192,32768):
        for f,(w,c) in cases.items():
            if n==32768 and f not in ('wide_gaps','shared_window','dense_exclusions','trillion_width'):continue
            for rep in range(5):
                k=make(f,n,w,c,rep)
                assert len(k)==n and min(k)>=0 and max(k)<2**64 and all(a<=b for a,b in zip(k,k[1:]))
                a=array('Q',k)
                if sys.byteorder!='little':a.byteswap()
                data=a.tobytes();name=f'{f}-{n}-{rep}.u64le';(out/name).write_bytes(data)
                wr.writerow((f,n,w,c,rep,name,hashlib.sha256(data).hexdigest()))
os.replace(out/'manifest.tmp',out/'manifest.csv')
print('Phase fixtures ready')
