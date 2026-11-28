"""Fetch only Pennsylvania SNAP data, normalize undirected edges, and retain original IDs."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import time
import urllib.request
import numpy as np

URL='https://snap.stanford.edu/data/roadNet-PA.txt.gz'
SHA='450b8733635d887466a2b96b26411f6e62caf7006f8a264f59cf9b5d75cdf549'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path); parser.add_argument('output',type=Path)
    args=parser.parse_args()
    if not args.archive.exists():
        with urllib.request.urlopen(URL,timeout=120) as f: args.archive.write_bytes(f.read())
    if hashlib.sha256(args.archive.read_bytes()).hexdigest()!=SHA: raise ValueError('wrong PA archive digest')
    start=time.perf_counter_ns()
    with gzip.open(args.archive,'rt') as f: raw=np.loadtxt(f,dtype=np.uint32)
    loaded=time.perf_counter_ns()
    if raw.ndim!=2 or raw.shape[1]!=2: raise ValueError('expected an edge table')
    n=int(raw.max())+1
    if n>=2**31: raise ValueError('vertex ID exceeds signed result/index contract')
    u,v=raw.T.astype(np.uint64)
    arcs=np.unique(np.concatenate(((u<<32)|v,(v<<32)|u)))
    if len(arcs)>=2**32: raise ValueError('offset range exceeds uint32')
    counts=np.bincount((arcs>>32).astype(np.int64),minlength=n)
    offsets=np.concatenate(([0],counts.cumsum())).astype('<u4')
    neighbors=arcs.astype('<u4')
    nonisolated=np.flatnonzero(counts)
    roots=[int(nonisolated[(2*k+1)*len(nonisolated)//16]) for k in range(8)]
    built=time.perf_counter_ns()
    args.output.mkdir(parents=True,exist_ok=True)
    with (args.output/'graph.bin').open('wb') as f:
        f.write(b'ROADCSR1'); f.write(np.array([n,len(arcs),*roots],dtype='<u4').tobytes())
        f.write(offsets.tobytes()); f.write(neighbors.tobytes())
    meta=dict(url=URL,archive_sha256=SHA,csr_sha256=hashlib.sha256((args.output/'graph.bin').read_bytes()).hexdigest(),
              raw_rows=len(raw),output_id_slots=n,nonisolated=len(nonisolated),empty_id_slots=n-len(nonisolated),
              self_loops=int(np.count_nonzero(u==v)),unique_arcs=len(arcs),roots=roots,
              csr_payload_bytes=offsets.nbytes+neighbors.nbytes,parse_ns=loaded-start,normalize_ns=built-loaded,
              numpy=np.__version__)
    (args.output/'graph.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(json.dumps(meta))
if __name__=='__main__': main()
