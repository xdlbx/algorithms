"""Make two actual vendor streams; each record retains original file row order before stable sorting."""
from pathlib import Path
import argparse, csv, hashlib
import numpy as np
import pyarrow.parquet as pq
import datetime
p=argparse.ArgumentParser()
p.add_argument('taxi_cache',type=Path);p.add_argument('pbbs_data',type=Path);p.add_argument('out',type=Path)
a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
provenance = Path(__file__).with_name('source-hashes.csv')
for record in csv.DictReader(provenance.open()):
    if record['type'] == 'taxi':
        source = a.taxi_cache / record['name']
    elif record['role'] == 'u64le_input_sha256':
        source = a.pbbs_data / (record['name'] + '-1000000.u64le')
    else:
        continue
    digest=hashlib.sha256()
    with source.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):digest.update(chunk)
    if digest.hexdigest()!=record['sha256']:raise ValueError('Source digest mismatch: '+str(source))
cols=['fixture','left','right','left_n','right_n','sha_left','sha_right']
rows=[]
def save(id,A,B):
    names=[]
    for i,stream in enumerate([A,B]):
        order=np.argsort(stream[:,0],kind='stable')
        path=a.out/f'{id}-{i}.u64le'
        stream[order].astype('<u8').tofile(path)
        names.append(path.name)
    rows.append([id,*names,len(A),len(B),*(hashlib.sha256((a.out/name).read_bytes()).hexdigest() for name in names)])
for month in ['02','10']:
    pm=a.taxi_cache/f'yellow-2019-{month}.parquet'
    table=pq.read_table(pm,columns=['VendorID','tpep_pickup_datetime'])
    ticks=table[1].to_numpy().astype('datetime64[s]').astype(np.int64)
    supplier=table[0].to_numpy()
    for d in [2,5,8,11,14,17,20,23]:
        day=f'2019-{month}-{d:02}'
        low=np.datetime64(day+'T07:00:00','s').astype(np.int64)
        mask=(ticks>=low)&(ticks<low+17*3600)&np.isin(supplier,[1,2])
        ii=np.flatnonzero(mask)
        ii=ii[np.argsort(ticks[ii],kind='stable')[:32768]]
        inputs=[]
        for vendor in [1,2]:
            xs=ii[supplier[ii]==vendor];xs.sort()
            inputs.append(np.column_stack([ticks[xs],xs]))
        save('taxi-'+day,*inputs)
for family in ['randomSeq','exptSeq']:
    n=1000000
    v=np.fromfile(a.pbbs_data/f'{family}-{n}.u64le',dtype='<u8')
    pair=np.column_stack([v,np.arange(n,dtype='uint64')])
    save('pbbs-'+family,*np.array_split(pair,2))
for case in ['duplicates','disjoint','alternating']:
    length=16384
    i=np.arange(length,dtype='uint64')
    if case=='duplicates':A,B=i//1024,i//1024
    elif case=='disjoint':A,B=i,i+length
    else:A,B=2*i,2*i+1
    save('control-'+case,np.column_stack([A,i]),np.column_stack([B,i+length]))
with (a.out/'manifest.csv').open('w') as f:
    out=csv.writer(f,lineterminator='\n');out.writerow(cols);out.writerows(rows)
