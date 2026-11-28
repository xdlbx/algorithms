"""Run or reproduce the preregistered census-income discovery. Input coordinates stay out of Git."""
import argparse
from array import array
import csv
import ctypes
from functools import partial
import hashlib
import importlib.metadata as md
import itertools
import json
import os
from pathlib import Path
import platform
import random
import shutil
import subprocess
import sys
from time import get_clock_info, perf_counter_ns
import urllib.request
from zipfile import ZipFile

import numpy as np
from pyroaring import BitMap

HERE = Path(__file__).resolve().parent
UPSTREAM = '929d8088817840f43ffaa8592b49373b5a2d43b2'
URL = f'https://raw.githubusercontent.com/RoaringBitmap/real-roaring-datasets/{UPSTREAM}/census-income.zip'
ARCHIVE_SHA = 'dee51384493553b393d0fb50d0d6db9d41c7292dbc54b6a34fd3cfd5413a2326'
METHODS = ('bracket','merge','branchless','gallop','dispatch','clip-dispatch','dense-dispatch','vector4',
           'pyroaring-build','numpy','python-set','pyroaring-prepared')
ROUTES = ('empty','disjoint','clipped_empty','dense_left','dense_right','fallback')
SEEDS = {'A':582013,'B':582014}
MIN_NS, MAX_CALLS = 500_000,8192

def sha(data): return hashlib.sha256(data).hexdigest()

def file_sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def dump(path, obj):
    path.write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')

def write_rows(path, rows):
    with path.open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0].keys()); out.writeheader(); out.writerows(rows)

def packed(values):
    a=array('I',values)
    if a.itemsize != 4: raise RuntimeError('array I is not uint32 on this host')
    return a

def operands(zip_path):
    if file_sha(zip_path)!=ARCHIVE_SHA: raise ValueError('archive SHA mismatch')
    inputs, members = [], []
    with ZipFile(zip_path) as z:
        names=[f'census-income.csv{i}.txt' for i in range(200)]
        if sorted(names)!=sorted(z.namelist()): raise ValueError('archive inventory differs')
        for i,name in enumerate(names):
            data=z.read(name); values=packed(map(int,data.strip().split(b',')))
            if any(a>=b for a,b in zip(values,itertools.islice(values,1,None))):
                raise ValueError('unsorted or duplicate keys in '+name)
            inputs.append(values)
            members.append(dict(id=i,member=name,n=len(values),text_sha256=sha(data)))
    return inputs,members

class Native:
    def __init__(self,path):
        lib=ctypes.CDLL(str(path))
        self.count=lib.count_u32
        args=[ctypes.c_void_p,ctypes.c_size_t]*2
        self.count.argtypes=[ctypes.c_uint,*args]; self.count.restype=ctypes.c_uint64
        self.route=lib.bracket_route
        self.route.argtypes=args; self.route.restype=ctypes.c_uint
    def query(self,mode,a,b):
        # buffer_info and the FFI call are repeated inside each timed invocation.
        ap,an=a.buffer_info(); bp,bn=b.buffer_info()
        return self.count(mode,ap,an,bp,bn)
    def route_of(self,a,b):
        return ROUTES[self.route(*a.buffer_info(),*b.buffer_info())]

def functions(native,a,b,index_a,index_b):
    f={name:partial(native.query,idx,a,b) for idx,name in enumerate(METHODS[:8])}
    f['pyroaring-build']=lambda: BitMap(a).intersection_cardinality(BitMap(b))
    f['numpy']=lambda: np.intersect1d(np.frombuffer(a,np.uint32),np.frombuffer(b,np.uint32),assume_unique=True).size
    f['python-set']=lambda: len(set(a)&set(b))
    f['pyroaring-prepared']=lambda: index_a.intersection_cardinality(index_b)
    return f

def checked(native):
    alphabet=(0,1,2,2**31,2**32-2,2**32-1)
    xs=[packed(s) for n in range(7) for s in itertools.combinations(alphabet,n)]
    extra=[([],[]),([0],[]),([0,1],[2,3]),([1,100],[9,10,11,12]),([11,12,13],[1,10,12,20]),
           (range(500),range(12,900)),(range(0,1400,11),range(0,1400,10)),
           (range(0,14000,900),range(14000)),(range(2**32-1024,2**32),range(2**32-9,2**32))]
    rng=random.Random(490111)
    for _ in range(128):
        extra.append((sorted(rng.sample(range(2000),rng.randrange(3,170))),
                      sorted(rng.sample(range(2000),rng.randrange(3,190)))))
    checked_pairs=0; routes=set()
    for a,b in itertools.chain(itertools.product(xs,repeat=2),
                               ((packed(a),packed(b)) for a,b in extra)):
        expected=len(set(a)&set(b)); before=(a.tobytes(),b.tobytes())
        for name,f in functions(native,a,b,BitMap(a),BitMap(b)).items():
            got=f()
            if got!=expected: raise ValueError((name,list(a),list(b),got,expected))
        if before!=(a.tobytes(),b.tobytes()): raise ValueError('mutated inputs')
        routes.add(native.route_of(a,b)); checked_pairs+=1
    if routes!=set(ROUTES): raise ValueError('untested routes: '+str(set(ROUTES)-routes))
    return dict(pairs=checked_pairs,exhaustive_pairs=4096,extra_pairs=len(extra),methods=len(METHODS),
                comparisons=checked_pairs*len(METHODS),routes=sorted(routes),input_preservation=True)

def fixtures(zip_path,native):
    xs,members=operands(zip_path)
    pairs=[]
    for i,(a,b) in enumerate(zip(xs,xs[1:])):
        pairs.append(dict(i=i,group=1+8*i//199,left=i,right=i+1,left_n=len(a),right_n=len(b),
                          expected=len(set(a)&set(b)),route=native.route_of(a,b)))
    return xs,members,pairs

def worker(args):
    native=Native(args.library.resolve())
    xs,members,pairs=fixtures(args.archive,native)
    if args.worker=='A':
        write_rows(args.out/'members.csv',members); write_rows(args.out/'fixtures.csv',pairs)
    else:
        # Recompute both manifests in the second process and compare complete rows.
        for name,rows in [('members',members),('fixtures',pairs)]:
            with (args.out/(name+'.csv')).open() as f:
                if list(csv.DictReader(f))!=[{k:str(v) for k,v in r.items()} for r in rows]:
                    raise ValueError(name+' changed between workers')
    bitmaps=[BitMap(x) for x in xs]
    queries=[functions(native,xs[i],xs[i+1],bitmaps[i],bitmaps[i+1]) for i in range(199)]
    fields=['worker','pid','round','order','i','group','method','expected','calls','elapsed_ns','resolved']
    rng=random.Random(SEEDS[args.worker]); order=0; total_calls=0
    with (args.out/('worker-'+args.worker+'.csv')).open('w',newline='') as handle:
        out=csv.DictWriter(handle,fieldnames=fields); out.writeheader()
        for rnd in range(1,4):
            ids=list(range(199)); rng.shuffle(ids)
            for i in ids:
                names=list(METHODS); rng.shuffle(names)
                for name in names:
                    expected=pairs[i]['expected']; query=queries[i][name]; calls=elapsed=0
                    while calls<MAX_CALLS and (calls<3 or elapsed<MIN_NS):
                        start=perf_counter_ns(); result=query(); stop=perf_counter_ns()
                        if result!=expected: raise ValueError((args.worker,rnd,i,name,result,expected))
                        elapsed+=stop-start; calls+=1
                    order+=1; total_calls+=calls
                    out.writerow(dict(worker=args.worker,pid=os.getpid(),round=rnd,order=order,i=i,
                                      group=pairs[i]['group'],method=name,expected=expected,calls=calls,
                                      elapsed_ns=elapsed,resolved=int(calls>=3 and elapsed>=MIN_NS)))
            handle.flush()
            print(f'worker {args.worker} round {rnd} complete',flush=True)
    if any(digest!=sha(x.tobytes()) for digest,x in zip(args.input_digests,xs)):
        raise ValueError('a worker mutated an input')
    print(f'worker {args.worker}: {order} measured batches; {total_calls} checked calls',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['fetch','run','check','worker'])
    p.add_argument('--archive',type=Path,required=True)
    p.add_argument('--out',type=Path,default=HERE/'results')
    p.add_argument('--library',type=Path); p.add_argument('--worker',choices=SEEDS)
    p.add_argument('--lock',type=Path); p.add_argument('--build-dir',type=Path)
    args=p.parse_args()
    if args.command=='fetch':
        if not args.archive.exists():
            with urllib.request.urlopen(URL,timeout=120) as src: args.archive.write_bytes(src.read())
        if file_sha(args.archive)!=ARCHIVE_SHA: raise ValueError('archive SHA mismatch')
        return
    if args.command=='worker':
        xs,_=operands(args.archive); args.input_digests=[sha(x.tobytes()) for x in xs]; del xs
        worker(args); return
    if not args.build_dir: p.error('--build-dir required for build and validation')
    args.build_dir.mkdir(parents=True,exist_ok=True); build=args.build_dir.resolve()
    so=build/('libcounts.dylib' if sys.platform=='darwin' else 'libcounts.so')
    cc=shutil.which(os.environ.get('CXX','clang++'))
    if not cc: raise RuntimeError('C++ compiler missing')
    nativeflag='-mcpu=native' if platform.machine() in ('arm64','aarch64') else '-march=native'
    flags=['-std=c++20','-O3','-DNDEBUG',nativeflag,'-Wall','-Wextra','-Werror','-shared','-fPIC']
    subprocess.run([cc,*flags,HERE/'counts.cpp','-o',so],check=True)
    correctness=checked(Native(so))
    print('checked',correctness,flush=True)
    if args.command=='check': return
    if not args.lock: p.error('--lock requires an explicit shared host timing lock')
    args.out.mkdir(parents=True,exist_ok=True)
    if any((args.out/name).exists() for name in ('worker-A.csv','worker-B.csv')):
        raise ValueError('choose a fresh results directory to preserve previous observations')
    ci=get_clock_info('perf_counter')
    info=dict(python=sys.version,platform=platform.platform(),machine=platform.machine(),byteorder=sys.byteorder,
              packages={k:md.version(k) for k in ('numpy','pyroaring')},archive_sha256=file_sha(args.archive),
              compiler=subprocess.check_output([cc,'--version'],text=True).strip(),compiler_flags=flags,
              source_sha256={n:file_sha(HERE/n) for n in ('counts.cpp','study.py','PLAN.md')},
              library_sha256=file_sha(so),clock=dict(implementation=ci.implementation,resolution_s=ci.resolution),
              worker_seeds=SEEDS,correctness=correctness,parallel_workers=False)
    if sys.platform=='darwin':
        info['cpu']=subprocess.check_output(['sysctl','-n','machdep.cpu.brand_string'],text=True).strip()
        info['power']=subprocess.check_output(['pmset','-g','batt'],text=True).strip().splitlines()[0]
    dump(args.out/'environment.json',info)
    import fcntl
    with args.lock.open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        for w in SEEDS:
            subprocess.run([sys.executable,__file__,'worker','--worker',w,'--out',args.out,
                            '--library',so,'--archive',args.archive],check=True)

if __name__=='__main__': main()
