import csv
from hashlib import sha256
import os
from pathlib import Path
import struct
import sys
from time import perf_counter_ns
if os.environ.get('CADENCE_EXTENSIONS'):
    sys.path.insert(0,os.environ['CADENCE_EXTENSIONS'])
from cadence_controls import METHODS


def main(mode,worker,schedule,fixtures,output):
    if mode=='cython':
        for module in ('cadence_controls','cadence_fold_counter','phase_window_counter','anchor_mask_counter','benchmark','projected','baselines','early'):
            if not sys.modules[module].__file__.endswith(('.so','.pyd')):
                raise RuntimeError('unexpected interpreted module '+module)
    if mode=='pypy': assert sys.implementation.name=='pypy'
    if mode=='cpython': assert sys.implementation.name=='cpython'
    # All runtimes use data-independent warmup. It includes full, partial and
    # empty phase sets on public-coordinate examples with no recorded inputs.
    examples=[([11*i for i in range(80)],7,1,want) for want in (7,)]
    examples += [([0,1,7],7,1,0), ([5,9],7,1,4), ([1,3,10,11],6,2,6)]
    for _ in range(180):
        for f in METHODS.values():
            for xs,w,c,answer in examples: assert f(xs,w,c)==answer
    cols='source stage id n w c'.split()
    with open(schedule) as f,open(output,'w',newline='') as out:
        wr=csv.writer(out,lineterminator='\n');wr.writerow(['mode','worker',*cols,'method','order','elapsed_ns','calls','result'])
        for r in csv.DictReader(f):
            raw=(Path(fixtures)/r['path']).read_bytes()
            assert sha256(raw).hexdigest()==r['sha256']
            n,w,c,expected=(int(r[k]) for k in ('n','w','c','expected'))
            xs=list(struct.unpack(f'<{n}Q',raw))
            for order,name in enumerate(r['methods'].split('|')):
                fcn=METHODS[name]
                if fcn(xs,w,c)!=expected: raise ValueError((r,name))
                total=calls=0
                chunk=1
                while True:
                    start=perf_counter_ns()
                    for _ in range(chunk):
                        if fcn(xs,w,c)!=expected: raise ValueError(name)
                    total+=max(1,perf_counter_ns()-start)
                    calls+=chunk
                    if total>=250_000 or calls>=4096: break
                    chunk=min(4096-calls,max(1,(500_000-total)*calls//total))
                wr.writerow([mode,worker,*(r[k] for k in cols),name,order,total,calls,expected])
            out.flush()
if __name__=='__main__': main(*sys.argv[1:])
