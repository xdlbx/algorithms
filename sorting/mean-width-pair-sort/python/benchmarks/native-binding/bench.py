"""Paired CPython list and ndarray measurements. Full sorted results are checked off-clock."""
import csv
import ctypes
import hashlib
import sys
from collections import defaultdict
from pathlib import Path
from random import Random
from time import perf_counter_ns

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mean_width_pair_sort import sort_in_place
sys.path.insert(0, str(HERE.parents[3]/"exact-slot-sort/python/benchmarks"))
from benchmark import histogram_or_radix

ROUTE = ("trivial", "placed", "pairs", "collision_fallback", "std_sort")
FIELDS = ("language", "family", "n", "rep", "sha256", "contract", "method", "order",
          "elapsed_ns", "abi_ns", "route", "verified")

def main(lib, manifest, output, public_library=None):
    bridge=ctypes.CDLL(str(lib)).bench_sort_u64
    bridge.argtypes=(ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int)
    bridge.restype=ctypes.c_int
    def invoke(a,kernel):
        started=perf_counter_ns()
        code=bridge(a.ctypes.data,len(a),kernel)
        ns=perf_counter_ns()-started
        if code<0:
            raise RuntimeError(f"native failure {code}")
        return ROUTE[code], ns
    def ffi(kernel, ordinary):
        def run(data):
            a=np.asarray(data,dtype=np.uint64) if ordinary else data
            route, ns=invoke(a,kernel)
            if ordinary:
                data[:]=a.tolist()
            return route,ns
        return run
    def numpy_method(name,ordinary):
        def run(data):
            a=np.asarray(data,dtype=np.uint64) if ordinary else data
            if name=="histogram":
                route=histogram_or_radix(a)
            else:
                a.sort(kind=name)
                route=name
            if ordinary:
                data[:]=a.tolist()
            return route,""
        return run
    methods={("object","pure-port"):lambda data:(sort_in_place(data),""),
             ("object","list-sort"):lambda data:(data.sort() or "list_sort","")}
    for contract in ("object","ndarray"):
        ordinary=contract=="object"
        methods[contract,"ffi-mean-width"]=ffi(0,ordinary)
        methods[contract,"ffi-std-sort"]=ffi(1,ordinary)
        for kind in ("stable","quicksort","heapsort","histogram"):
            methods[contract,"numpy-"+kind]=numpy_method(kind,ordinary)
    if public_library is not None:
        from mean_width_pair_sort_native import NativeMeanWidthPairSort
        public = NativeMeanWidthPairSort.load(public_library)
        methods = {key:run for key,run in methods.items() if key[0]=="object"}
        methods["object","public-native"] = lambda data:(public.sort_in_place(data),"")
    assert bridge(None,0,0)==0 and bridge(None,1,0)==-1 and bridge(None,0,8)==-1
    for keys in ([], [2**64-1], [2**64-1,0], [3,1,1,1,0], [10,8,6,4,2]):
        a=np.array(keys,dtype=np.uint64)
        route,_=invoke(a,0)
        expected=keys.copy()
        assert route==sort_in_place(expected) and a.tolist()==expected==sorted(keys)
    # Byte-string callers can supply any alignment. memcpy is part of this ABI.
    backing=bytearray(b"x"+np.array([2**64-1,0,7],dtype=np.uint64).tobytes())
    ptr=ctypes.addressof(ctypes.c_ubyte.from_buffer(backing))+1
    assert bridge(ptr,3,0)>=0
    assert np.frombuffer(backing,dtype=np.uint64,offset=1).tolist()==[0,7,2**64-1]
    rng=Random(19367)
    with manifest.open() as f:
        blocks=defaultdict(list)
        for r in csv.DictReader(f): blocks[int(r["rep"])].append(r)
    with output.open("w",newline="") as f:
        out=csv.writer(f,lineterminator="\n");out.writerow(FIELDS)
        for rep, rows in sorted(blocks.items()):
            rng.shuffle(rows)
            for r in rows:
                raw=(manifest.parent/r["path"]).read_bytes()
                n=int(r["n"])
                assert len(raw)==8*n and hashlib.sha256(raw).hexdigest()==r["sha256"]
                original=np.frombuffer(raw,dtype="<u8").astype(np.uint64,copy=False)
                source=original.tolist()
                expected=sorted(source)
                order=list(methods);rng.shuffle(order)
                routes=set()
                for idx,(contract,name) in enumerate(order):
                    data=source.copy() if contract=="object" else original.copy()
                    start=perf_counter_ns()
                    route,abi=methods[contract,name](data)
                    elapsed=perf_counter_ns()-start
                    actual=data if contract=="object" else data.tolist()
                    if actual!=expected: raise AssertionError((r["path"],contract,name))
                    if name in ("pure-port","ffi-mean-width","public-native"): routes.add(route)
                    if rep: out.writerow(("python",r["family"],n,rep,r["sha256"],contract,name,idx,elapsed,abi,route,"yes"))
                assert len(routes)==1,(r,routes)
            f.flush()
if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
