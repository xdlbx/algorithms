"""Build the prespecified green-taxi fixtures and exhaustive physical oracle."""
import argparse,csv,hashlib,urllib.request
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
def write(path,header,body):
 with path.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(header.split(','));w.writerows(body)
def main():
 p=argparse.ArgumentParser()
 p.add_argument('cache',type=Path);p.add_argument('out',type=Path);p.add_argument('--offline',action='store_true');a=p.parse_args()
 a.cache.mkdir(parents=True,exist_ok=True);(a.out/'keys').mkdir(parents=True,exist_ok=True)
 src=[];m=[];availability=[];peaks=[];profiles=[];density=[]
 for month,stage in [('03','march'),('09','september')]:
  fname=f'green_tripdata_2018-{month}.parquet';url=f'https://d37ci6vzurychx.cloudfront.net/trip-data/{fname}';f=a.cache/fname
  if not f.exists():
   if a.offline:raise SystemExit(f'Missing source {fname}')
   with urllib.request.urlopen(url,timeout=90) as response:(a.cache/(fname+'.part')).write_bytes(response.read())
   (a.cache/(fname+'.part')).replace(f)
  src.append([fname,url,f.stat().st_size,hashlib.sha256(f.read_bytes()).hexdigest()])
  stamp=pq.read_table(f,columns=['lpep_pickup_datetime']).column(0).to_numpy().astype('datetime64[s]')
  for d in [2,5,8,11,14,17,20,23]:
   day=f'2018-{month}-{d:02}';today=np.datetime64(day+'T07:00:00','s');end=today+np.timedelta64(17,'h')
   events=stamp[(stamp>=today)&(stamp<end)].astype('int64')
   availability.append([stage,day,len(events),4096,min(4096,len(events)),'complete' if len(events)>=4096 else 'short'])
   if len(events)<4096:continue
   x=np.sort(events)[:4096];path=f'keys/green-{day}.u64le';data=x.astype('<u8').tobytes();(a.out/path).write_bytes(data);sha=hashlib.sha256(data).hexdigest()
   span=int(x[-1]-x[0]);distinct=len(np.unique(x));density.append([stage,day,4096,int(x[0]),int(x[-1]),span,distinct,len(x)/(span+1),distinct/(span+1),len(x)/distinct])
   for width in (60,300):
    heights=[]
    for phase in range(width):
     bins=np.floor_divide(x-phase,width)
     heights.append(int(np.bincount(bins-bins.min()).max()))
    h=np.bincount(heights);answer='|'.join(f'{k}:{v}' for k,v in enumerate(h) if v)
    assert int(h.sum())==width
    peaks.extend([stage,day,width,i,z] for i,z in enumerate(heights));profiles.append(['green-taxi',stage,day,len(x),width,answer])
    m.append(['green-taxi',stage,day,len(x),width,path,sha])
 for name,header,body in [('sources.csv','file,url,bytes,sha256',src),('manifest.csv','source,stage,id,n,w,path,sha256',m),('availability.csv','stage,id,available,planned_n,selected_n,status',availability),('answers.csv','source,stage,id,n,w,profile',profiles),('phase-peaks.csv','stage,id,w,phase,peak',peaks),('density.csv','stage,id,n,first,last,span,distinct,events_per_site,occupied_site_fraction,events_per_occupied_site',density)]:
  write(a.out/name,header,body)
 print('complete dates',len(density),'short',len(availability)-len(density),'exhaustive physical phases',len(peaks))
if __name__=='__main__':main()
