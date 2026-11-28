"""Check all observed traces and derive the historical-control sensitivity."""
import argparse,csv,hashlib
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import median
def rows(p):
 with p.open() as f:return list(csv.DictReader(f))
p=argparse.ArgumentParser();p.add_argument('corpus',type=Path);p.add_argument('results',type=Path);a=p.parse_args()
data=defaultdict(dict)
keys=lambda r:tuple(r[k] for k in ['source','stage','id','n','w'])
truth={keys(r):r['profile'] for r in rows(a.corpus/'answers.csv')};manifest={keys(r):r for r in rows(a.corpus/'manifest.csv')};assert len(manifest)==96 and truth.keys()==manifest.keys()
all_methods={'rank-sectors','rank-global','aligned-prune','all-pairs','point-sweep','folded-envelope','threshold-windows','isolated-cluster','static-bin-table','dense-rank','dense-freq8'}
total=calls=0
for worker in 'AB':
 for arm in ('discovery','confirmation'):
  expected={}
  for q,s in manifest.items():
   if q[1]!=arm:continue
   body=(a.corpus/s['path']).read_bytes();assert hashlib.sha256(body).hexdigest()==s['sha256'] and len(body)==8*int(s['n'])
   for method in all_methods|({'physical'} if int(s['n'])*int(s['w'])<=4_000_000 else set()):
    expected[(q,method)]=(s['sha256'],truth[q])
  schedules=rows(a.results/f'{worker}-{arm}-schedule.csv')
  assert sum(len(s['methods'].split('|')) for s in schedules)==len(expected)
  for s in rows(a.results/f'{worker}-{arm}.csv'):
   sha,answer=expected.pop((keys(s),s['method']))
   assert s['worker']==worker and s['verified']=='yes' and s['language']=='go' and s['sha256']==sha and s['profile']==answer
   c,t=int(s['calls']),int(s['elapsed_ns']);assert c>=5 and t>=5_000_000
   data[s['source'],int(s['w']),worker,arm,s['id']][s['method']]=Fraction(t,c);total+=1;calls+=c
  assert not expected
with (a.results/'matched-historical-controls.csv').open('w') as f:
 wr=csv.writer(f,lineterminator='\n')
 wr.writerow('language,source,w,worker,stage,wins,groups,median_candidate_over_fastest,leaders'.split(','))
 for source,width in sorted({k[:2] for k in data}):
  for worker in 'AB':
   for stage in ('discovery','confirmation'):
    wins=[];leaders=Counter()
    for k,v in data.items():
     if k[:4]!=(source,width,worker,stage):continue
     method=min((s for s in v if s not in {'rank-sectors','dense-rank','dense-freq8'}),key=v.get)
     wins.append(v['rank-sectors']/v[method]);leaders[method]+=1
    wr.writerow(['go',source,width,worker,stage,sum(x<1 for x in wins),len(wins),float(median(wins)),'|'.join(f'{a}:{v}' for a,v in sorted(leaders.items()))])
print(f"Verified {total} method observations, {calls} timed outputs, {len(manifest)} independently checked fixtures/widths")
