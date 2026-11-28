"""Controls for fresh calls on ordinary and already-packed ticks."""
from array import array
from collections import Counter
from itertools import accumulate
from pathlib import Path
import ctypes
import os
import sys
HERE=Path(__file__).resolve().parent
ROOT=Path(os.environ.get('RANK_STUDY_REPO',HERE.parents[4]))
rank=ROOT/'intervals/rank-raster-profile/python'
past=ROOT/'intervals/peak-pair-profile/python'
sys.path[:0]=[str(rank),str(past/'benchmarks'),str(past)]
if os.environ.get('RANK_STUDY_EXT'):sys.path.insert(0,os.environ['RANK_STUDY_EXT'])
import rank_raster_profile as rank_public
from peak_pair_profile import profile as pair
from folded_scan import folded_scan

def dense(ticks,w):
    n=len(ticks)
    if n<2 or ticks[0]==ticks[-1]:return [(n,w)]
    base=int(ticks[0])
    size=int(ticks[-1])-base+1
    if w>65536 or size>min(4<<20,16*n+1):
        return rank_public._sparse(ticks,w)
    length=((size+w-1)//w+2)*w
    counts=[0]*length
    for x in ticks: counts[x-base+w+1]+=1
    prefix=list(accumulate(counts))
    cols=[0]*w
    for begin in range(0,length-w,w):
        for j in range(w):
            d=prefix[begin+w+j]-prefix[begin+j]
            if d>cols[j]:cols[j]=d
    return sorted(Counter(cols).items())


def numpy_dense(ticks,w,variant,pack=False):
    import numpy as np
    n=len(ticks)
    if n<2 or ticks[0]==ticks[-1]:return [(n,w)]
    size=int(ticks[-1])-int(ticks[0])+1
    if w>65536 or size>min(4<<20,16*n+1) or (variant=='hist32' and n>=1<<32):
        return rank_public._sparse(ticks,w)
    if pack and not isinstance(ticks,array): ticks=array('Q',ticks)
    a=np.frombuffer(ticks,dtype=np.uint64) if isinstance(ticks,array) else np.asarray(ticks,dtype=np.uint64)
    x=(a-a[0]).view(np.int64)
    length=((size+w-1)//w+2)*w
    prefix=np.zeros(length,dtype=np.uint32 if variant=='hist32' else np.int64)
    if variant in ('hist','hist32'):
        np.cumsum(np.bincount(x,minlength=size),dtype=prefix.dtype,out=prefix[w+1:w+size+1])
    elif variant=='boundaries':
        prefix[w+1:w+size+1]=np.searchsorted(x,np.arange(size),side='right')
    else:
        ends=np.r_[np.flatnonzero(x[1:]!=x[:-1]),n-1]
        prefix[w+1+x[ends]]=ends+1
        part=prefix[w+1:w+size+1]
        np.maximum.accumulate(part,out=part)
    prefix[w+size:]=n
    peak=(prefix[w:]-prefix[:-w]).reshape(-1,w).max(axis=0)
    counts=np.bincount(peak)
    present=np.flatnonzero(counts)
    return list(zip(present.tolist(),counts[present].tolist()))

def methods(library,numpy,ffi):
    m={'pure-rank':rank_public.profile,'pure-histogram':dense,'peak-pair':pair,'folded-scan':folded_scan,
       'residue-sweep':lambda x,w:rank_public._sparse(x,w) if len(x) else [(0,w)]}
    if numpy:
        for variant in ('hist','hist32','boundaries','ends'):
            m['numpy-'+variant]=lambda x,w,v=variant:numpy_dense(x,w,v)
        m['numpy-packed-hist']=lambda x,w:numpy_dense(x,w,'hist',True)
    if ffi:
        api=rank_public.NativeProfile(library)
        ctrl=api._lib.rr_control
        ctrl.argtypes=[ctypes.c_uint,*api._args]
        ctrl.restype=ctypes.c_int
        m['native-rank']=api.profile
        for i,k in enumerate(('hist','bank4','bank8','merge','chronological','shared4','shared8','shared16'),1):
            m['native-'+k]=lambda x,w,index=i:api._call(ctrl,(index,),x,w)
    return m
