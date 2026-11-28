"""Recreate the prospectively selected NYC taxi event times from pinned Parquet files."""
import argparse
import csv
from datetime import date
from hashlib import sha256
from pathlib import Path
import struct
import urllib.request

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

HERE=Path(__file__).resolve().parent
DAYS=(2,5,8,11,14,17,20,23)
WIDTHS=(60,300,900,3600)
SIZE=32768
BASE='https://d37ci6vzurychx.cloudfront.net/trip-data/'

def digest(path):
    h=sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''): h.update(chunk)
    return h.hexdigest()

def extract(path,month):
    days={d:(date(2019,month,d)-date(1970,1,1)).days for d in DAYS}
    best={d:np.empty(0,dtype=np.int64) for d in DAYS}
    for batch in pq.ParquetFile(path).iter_batches(columns=['tpep_pickup_datetime'],batch_size=131072):
        col=batch.column(0).drop_null()
        divisor={'s':1,'ms':1000,'us':10**6,'ns':10**9}[col.type.unit]
        ticks=col.cast(pa.int64()).to_numpy()
        sec=ticks//divisor
        for d,day in days.items():
            chosen=(sec>=day*86400+7*3600)&(sec<(day+1)*86400)
            if not np.any(chosen): continue
            if np.any(ticks[chosen]%divisor): raise ValueError('unexpected fractional source ticks')
            items=np.concatenate((best[d],sec[chosen]))
            best[d]=np.partition(items,SIZE-1)[:SIZE] if len(items)>SIZE else items
    return {d:np.sort(items).tolist() for d,items in best.items()}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--offline',action='store_true')
    a=p.parse_args()
    a.cache.mkdir(exist_ok=True,parents=True)
    (a.output/'keys').mkdir(exist_ok=True,parents=True)
    known={}
    if (HERE/'sources.csv').exists():
        with (HERE/'sources.csv').open() as f: known={r['name']:r['sha256'] for r in csv.DictReader(f)}
    rows=[];groups=[];sources=[]
    for m,stage in [(4,'discovery'),(11,'confirmation')]:
        name=f'yellow_tripdata_2019-{m:02}.parquet'
        url=BASE+name
        path=a.cache/name
        if not path.exists():
            if a.offline: raise FileNotFoundError(path)
            temp=path.with_suffix('.partial')
            urllib.request.urlretrieve(url,temp)
            temp.replace(path)
        h=digest(path)
        if name in known and known[name]!=h: raise ValueError('original source changed: '+name)
        sources.append((name,url,h,path.stat().st_size))
        for d,xs in extract(path,m).items():
            id=f'2019-{m:02}-{d:02}'
            rel=f'keys/taxi-{id}.u64le'
            raw=struct.pack(f'<{len(xs)}Q',*xs)
            (a.output/rel).write_bytes(raw)
            groups.append(('taxi',stage,id,SIZE,len(xs),'complete' if len(xs)==SIZE else 'incomplete-diagnostic'))
            for w in WIDTHS:rows.append(('taxi',stage,id,len(xs),w,rel,sha256(raw).hexdigest()))
    for filename,headers,records in [('sources.csv','name url sha256 bytes',sources),
                                     ('manifest.csv','source stage id n w path sha256',rows),
                                     ('availability.csv','source stage id planned_n n status',groups)]:
        with (a.output/filename).open('w',newline='') as f:
            out=csv.writer(f,lineterminator='\n');out.writerow(headers.split());out.writerows(records)
    print(f'{len(rows)} queries, {len(groups)} source groups, {sum(r[-1]=="complete" for r in groups)} complete')
if __name__=='__main__': main()
