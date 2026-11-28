"""Independently reconstruct all eight published distance fingerprints with Python FIFO BFS."""
import argparse
from array import array
from collections import deque
import csv
import hashlib
import json
from pathlib import Path
import struct
import sys

def read_array(f,n):
    out=array('I')
    if out.itemsize!=4: raise RuntimeError('uint32 required')
    out.fromfile(f,n)
    if sys.byteorder!='little': out.byteswap()
    return out

def verify(csr,results):
    g=json.loads((results/'graph.json').read_text())
    if hashlib.sha256(csr.read_bytes()).hexdigest()!=g['csr_sha256']: raise ValueError('CSR digest differs')
    with csr.open('rb') as f:
        if f.read(8)!=b'ROADCSR1': raise ValueError('incorrect CSR format')
        n,m,*roots=struct.unpack('<10I',f.read(40))
        offsets=read_array(f,n+1);adj=read_array(f,m)
        if f.read(1): raise ValueError('unexpected trailing data')
    members=array('I',(i for i in range(n) if offsets[i]!=offsets[i+1]))
    if roots!=[members[(2*k+1)*len(members)//16] for k in range(8)] or roots!=g['roots']:
        raise ValueError('incorrect root selection')
    reports={}
    for w in ('A','B'):
        with (results/('worker-'+w+'.csv')).open() as f:
            for r in csv.DictReader(f):
                reports.setdefault(int(r['source']),set()).add(tuple(int(r[k]) for k in ('slots','reached','max_distance','oracle_fingerprint')))
    print('source,slots,reached,max_distance,oracle_fingerprint')
    for root in roots:
        ds=array('i',[-1])*n;ds[root]=0;todo=deque([root]);reached=1;greatest=0
        while todo:
            u=todo.popleft()
            for i in range(offsets[u],offsets[u+1]):
                v=adj[i]
                if ds[v]<0:
                    ds[v]=ds[u]+1;greatest=ds[v];reached+=1;todo.append(v)
        h=14695981039346656037
        for x in ds: h=((h^(x&0xffffffff))*1099511628211)&0xffffffffffffffff
        if reports.get(root)!={(n,reached,greatest,h)}: raise ValueError(f'independent graph mismatch at {root}')
        print(f'{root},{n},{reached},{greatest},{h}')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('csr',type=Path);p.add_argument('results',type=Path)
    a=p.parse_args();verify(a.csr,a.results)
