"""Same-list uint64 interface; all conversions owned by a competing method are timed."""
import csv
import importlib
import os
from pathlib import Path
import random
import sys
from time import perf_counter_ns
import numpy as np

root=Path(os.environ['ALGORITHMS_ROOT'])
source,reference,family,count,repeats=sys.argv[1:]
n=int(count);rep_count=int(repeats)
keys=np.fromfile(source,dtype='<u8').tolist()
expected=np.fromfile(reference,dtype='<u8').tolist()
assert len(keys)==len(expected)==n
methods={}
for leaf in sorted((root/'sorting').glob('*')):
    if leaf.name.endswith('-sort'):
        sys.path.insert(0,str(leaf/'python'))
        methods[leaf.name]=importlib.import_module(leaf.name.replace('-','_')).sort_in_place
from mean_width_pair_sort_native import NativeMeanWidthPairSort
native=NativeMeanWidthPairSort.load(os.environ['PBBS_MEAN_LIBRARY'])
methods['mean-width-native-binding']=native.sort_in_place
sys.path.insert(0,str(root/'sorting/exact-slot-sort/python/benchmarks'))
from benchmark import catalogue
for m in catalogue():
    if not m.native and (m.name.startswith('numpy-') or m.name=='python-list-sort'):
        methods[m.name]=m.run
rng=random.Random(20261128)
out=csv.writer(sys.stdout,lineterminator='\n')
for rep in range(rep_count+1):
    order=list(methods);rng.shuffle(order)
    for i,name in enumerate(order):
        xs=keys.copy()
        start=perf_counter_ns();route=methods[name](xs);elapsed=perf_counter_ns()-start
        if xs!=expected:raise RuntimeError((name,family,n))
        out.writerow(('python',family,n,rep,i,name,route,elapsed,'yes'))
