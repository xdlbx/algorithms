"""Recompute exact paired gate(s) from the two fresh native process workers."""
import argparse,csv,statistics
from fractions import Fraction
from collections import Counter,defaultdict
from pathlib import Path
from run import RANK,M
p=argparse.ArgumentParser();p.add_argument('results',type=Path);a=p.parse_args()
cases=defaultdict(dict)
for f in sorted(a.results.glob('?-*-*.csv')):
 worker,lang,arm=f.stem.split('-')
 for row in csv.DictReader(f.open()):
  key=worker,lang,arm,row['family'],int(row['n']),int(row['w']),row['id'];v=cases[key]
  if row['method'] in v:raise ValueError('duplicate observation')
  v[row['method']]=(int(row['elapsed_ns']),int(row['calls']),row['profile'])
rows=[];duels=[];sens=[]
for lang in ('cpp','java'):
 for w in (60,300,900,3600):
  begin=len(rows);passed=[]
  for worker in ('A','B'):
   line=dict(language=lang,algorithm='rank-raster-profile',method='package-rank',source='taxi',n=32768,w=w,worker=worker)
   gates=[]
   for arm in ('discovery','confirmation'):
    rs=[];resolution=True;leaders=Counter();times=[];family_data=defaultdict(list);minns=[]
    for k,v in sorted(cases.items()):
     if k[:3]!=(worker,lang,arm) or k[5]!=w:continue
     allowed={m for m in M if m!='direct' or 32768*w<=12000000}|{'package-rank'}
     assert set(v)==allowed and len({z[2] for z in v.values()})==1
     ts={m:Fraction(*pair[:2]) for m,pair in v.items()};ind=allowed-RANK-{'package-rank'}
     best=min(ind,key=lambda m:(ts[m],m));ratio=ts['package-rank']/ts[best];rs.append(ratio);times.append(ts['package-rank']);minns.append(min(ts['package-rank'],ts[best]));leaders[best]+=1
     for name in (best,'package-rank'):
      total,n,_=v[name];resolution &= (ts[name]>=1000 or n>=16 and total>=20000)
     duels.append(dict(language=lang,worker=worker,stage=arm,source='taxi',id=k[-1],n=32768,w=w,candidate='package-rank',fastest=best,candidate_ns=f'{float(ts["package-rank"]):.3f}',fastest_ns=f'{float(ts[best]):.3f}',fraction=f'{float(ratio):.8f}'))
     for m in sorted(RANK):family_data[m].append(ts[m]/ts['package-rank'])
    if len(rs)!=8:raise ValueError((worker,lang,arm,w,len(rs)))
    med=statistics.median(rs);wins=sum(z<1 for z in rs);gates.append(wins==8 and med<=Fraction(9,10) and resolution)
    for field,val in [('fraction',f'{float(med):.8f}'),('wins',wins),('groups',len(rs)),('min_fraction',f'{float(min(rs)):.8f}'),('max_fraction',f'{float(max(rs)):.8f}'),('candidate_ns',f'{float(statistics.median(times)):.2f}'),('min_ns',f'{float(min(minns)):.2f}'),('fastest','|'.join(f'{m}={i}' for m,i in sorted(leaders.items()))),('resolved',int(resolution))]:line[f'{arm}_{field}']=val
    for name,values in family_data.items():sens.append(dict(language=lang,worker=worker,stage=arm,source='taxi',n=32768,w=w,variant=name,median_vs_package=f'{float(statistics.median(values)):.8f}',groups=len(values)))
   line['worker_pass']=int(all(gates));rows.append(line);passed.append(all(gates))
  for r in rows[begin:]:r['external_pass']=int(all(passed))
for file,rec in [('summary.csv',rows),('paired.csv',duels),('sensitivities.csv',sens)]:
 with (a.results/file).open('w',newline='') as f:wr=csv.DictWriter(f,fieldnames=rec[0],lineterminator='\n');wr.writeheader();wr.writerows(rec)
