"""Build sparse peak-profile inputs. No phase results or method timings are inspected."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import date
import gzip
from hashlib import sha256
from pathlib import Path
import struct
import urllib.request

HERE=Path(__file__).resolve().parent
G='https://storage.googleapis.com/clusterdata-2011-2/'
NY='https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2019-'
OMIT={24,48,72,96,120,144,168,192,280,304,328,352,376,400,424,448}
DAY=(2,5,8,11,14,17,20,23)
N_JOB=20000;N_TAXI=32768
def digest(p):
    h=sha256()
    with p.open('rb') as f:
        for data in iter(lambda:f.read(1048576),b''):h.update(data)
    return h.hexdigest()

def main():
    import numpy as np
    import pyarrow as pa
    import pyarrow.parquet as pq
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('cache',type=Path);p.add_argument('output',type=Path);p.add_argument('--offline',action='store_true')
    a=p.parse_args();a.cache.mkdir(parents=True,exist_ok=True);(a.output/'keys').mkdir(parents=True,exist_ok=True)
    known={}
    if (HERE/'sources.csv').exists():known={r['name']:r['sha256'] for r in csv.DictReader((HERE/'sources.csv').open())}
    sources={};rows=[];availability=[]
    def fetch(name,url,expected=None):
        file=a.cache/name;file.parent.mkdir(parents=True,exist_ok=True)
        if not file.exists():
            if a.offline:raise FileNotFoundError(file)
            tmp=file.with_name(file.name+'.partial')
            for retry in range(3):
                try:
                    urllib.request.urlretrieve(url,tmp);tmp.replace(file);break
                except OSError:
                    if retry==2:raise
        h=digest(file)
        if (name in known and known[name]!=h) or (expected and expected!=h):raise ValueError('integrity check failed: '+name)
        sources[name]=(url,h,file.stat().st_size)
        return file
    sums=fetch('SHA256SUM',G+'SHA256SUM')
    gs={}
    for line in sums.read_text().splitlines():
        h,name=line.split();gs[name.lstrip('*')]=h
    fetch('schema.csv',G+'schema.csv',gs.get('schema.csv'))
    def shard(s):
        name=f'job_events/part-{s:05}-of-00500.csv.gz'
        return fetch(name,G+name,gs[name])
    allowed=[s for s in range(5,485) if s not in OMIT]
    with ThreadPoolExecutor(10) as pool:list(pool.map(shard,allowed))
    def write(source,stage,ident,xs,planned,ws):
        n=len(xs); rel=f'keys/{source}-{ident}.u64le'
        if any(x<0 for x in xs) or any(x>y for x,y in zip(xs,xs[1:])):raise ValueError(ident)
        raw=struct.pack(f'<{n}Q',*xs);(a.output/rel).write_bytes(raw);digest_=sha256(raw).hexdigest()
        availability.append((source,stage,ident,planned,n,'complete' if n==planned else 'incomplete-diagnostic'))
        for w in ws: rows.append((source,stage,ident,n,w,rel,digest_))
    for b in range(16):
        keys=[]
        for s in range(5+30*b,35+30*b):
            if s in OMIT:continue
            path=f'job_events/part-{s:05}-of-00500.csv.gz'
            with gzip.open(a.cache/path,'rt',newline='') as f:
                for r in csv.reader(f):
                    if r[1]=='' and r[3]=='0' and int(r[0])>0:
                        keys.append(int(r[0]))
                        if len(keys)==N_JOB:break
            if len(keys)==N_JOB:break
        write('cluster','discovery' if b<8 else 'confirmation',f'block-{b:02}',keys,N_JOB,(10**6,5*10**6,60*10**6))
    for m in [2,10]:
        file=fetch(f'yellow-2019-{m:02}.parquet',NY+f'{m:02}.parquet')
        pqfile=pq.ParquetFile(file)
        dts={d:(date(2019,m,d)-date(1970,1,1)).days for d in DAY}
        best={d:np.empty(0,dtype=np.int64) for d in DAY}
        for record in pqfile.iter_batches(columns=['tpep_pickup_datetime'],batch_size=131072):
            col=record.column(0).drop_null()
            unit=col.type.unit
            ticks=col.cast(pa.int64()).to_numpy()
            divisor={'s':1,'ms':1000,'us':10**6,'ns':10**9}[unit]
            sec=ticks//divisor
            for d,day in dts.items():
                mask=(sec>=day*86400+7*3600)&(sec<(day+1)*86400)
                if np.any(mask):
                    if np.any(ticks[mask]%divisor):raise ValueError('unexpected fractional pickup time, revisit precision before benchmarking')
                    sel=np.concatenate((best[d],sec[mask]))
                    best[d]=np.partition(sel,N_TAXI-1)[:N_TAXI] if len(sel)>N_TAXI else sel
        for d in DAY:
            write('taxi','discovery' if m==2 else 'confirmation',f'2019-{m:02}-{d:02}',np.sort(best[d]).tolist(),N_TAXI,(60,300,900))
    assert len(rows)==96 and len(availability)==32
    for file,fields,items in [('sources.csv','name,url,sha256,bytes',[(k,*v) for k,v in sorted(sources.items())]),('manifest.csv','source,stage,id,n,w,path,sha256',rows),('availability.csv','source,stage,id,planned_n,n,status',availability)]:
        with (a.output/file).open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow(fields.split(','));w.writerows(items)
    print('Built 32 groups and 96 queries; incomplete groups:',[(s,i,n) for s,st,i,N,n,kind in availability if kind!='complete'])
if __name__=='__main__':main()
