from array import array
import csv
from hashlib import sha256
import os
from pathlib import Path
import struct
import sys
from time import perf_counter_ns
if os.environ.get('RANK_STUDY_EXT'): sys.path.insert(0,os.environ['RANK_STUDY_EXT'])
from controls import methods

def encode(pairs): return '|'.join(f'{h}:{m}' for h,m in pairs)

def main(mode,worker,library,fixtures,schedule,output):
    if mode=='pypy': assert sys.implementation.name=='pypy'
    if mode=='cython':
        for name in ('rank_raster_profile','controls','peak_pair_profile','folded_scan'):
            assert sys.modules[name].__file__.endswith(('.so','.pyd')),name
    panel=methods(library,mode in ('cpython','cython'),True)
    xs=[(i//3)*4+(i%3)//2 for i in range(384)]
    for w in (5,37,128):
        for name,f in panel.items():
            for _ in range(18):
                if f(xs,w)!=f(array('Q',xs),w):raise ValueError(('warmup',name))
    with open(schedule) as f, open(output,'w',newline='') as out:
        wr=csv.writer(out,lineterminator='\n')
        fields=['source','stage','id','n','w','sha256','representation','batch']
        wr.writerow(['mode','worker',*fields,'method','order','elapsed_ns','calls','profile'])
        for row in csv.DictReader(f):
            raw=(Path(fixtures)/row['path']).read_bytes()
            if sha256(raw).hexdigest()!=row['sha256']:raise ValueError(row['path'])
            n,w=int(row['n']),int(row['w'])
            packed=array('Q');packed.frombytes(raw)
            if sys.byteorder!='little':packed.byteswap()
            assert len(packed)==n
            tick=packed if row['representation']=='packed' else packed.tolist()
            want=[tuple(map(int,p.split(':'))) for p in row['expected'].split('|')]
            for order,name in enumerate(row['methods'].split('|')):
                fn=panel[name]
                start=perf_counter_ns()
                result=fn(tick,w)
                elapsed=max(1,perf_counter_ns()-start);calls=1
                if result!=want: raise ValueError((row['id'],w,name,result,want))
                if elapsed<40000:
                    while calls<128 and elapsed<150000:
                        num=min(128-calls,max(1,(200000-elapsed)*calls//elapsed))
                        start=perf_counter_ns()
                        for _ in range(num):result=fn(tick,w)
                        elapsed+=max(1,perf_counter_ns()-start);calls+=num
                        if result!=want:raise ValueError((name,'batched'))
                wr.writerow([mode,worker,*(row[k] for k in fields),name,order,elapsed,calls,encode(result)])
            out.flush()
if __name__=='__main__':main(*sys.argv[1:])
