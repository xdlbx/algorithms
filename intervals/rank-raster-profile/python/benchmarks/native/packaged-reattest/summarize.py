"""Recompute C++ safety reattestation and intersect it with both earlier full panels."""
import argparse,csv,statistics
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('primary',type=Path);p.add_argument('expanded',type=Path);a=p.parse_args()
here=Path(__file__).resolve().parent;native=here.parent
import sys
sys.path.insert(0,str(native))
from run import RANK,M
extra=(native/'explicit-streams/added.txt').read_text().split()
def read(path):return list(csv.DictReader(path.open()))
prior=[{int(r['w']):bool(int(r['external_pass'])) for r in read(q/'summary.csv') if r['language']=='cpp'} for q in [a.primary,a.expanded]]
rows=[];pairs=[]
for w in (60,300,900,3600):
 groups=[];gates=[]
 for worker in ('A','B'):
  r=dict(language='cpp',algorithm='rank-raster-profile',source='taxi',n=32768,w=w,worker=worker,method='package-rank');arms=[]
  for arm in ('discovery','confirmation'):
   by=defaultdict(dict);obs=read(a.out/f'{worker}-cpp-{arm}.csv')
   for v in obs:
    if int(v['w'])!=w:continue
    g=by[v['id']];m=v['method'];assert m not in g;g[m]=(int(v['elapsed_ns']),int(v['calls']),v['profile'])
   assert len(by)==8
   rs=[];ts=[];leaders=Counter();resolved=True;minns=[]
   for group,g in sorted(by.items()):
    expected=set(M)|set(extra)|{'package-rank'}
    if w*32768>12000000:expected.remove('direct')
    assert set(g)==expected and len({o[2] for o in g.values()})==1
    t={m:Fraction(v[0],v[1]) for m,v in g.items()};best=min(expected-RANK-{'package-rank'},key=lambda m:(t[m],m));ratio=t['package-rank']/t[best]
    rs.append(ratio);ts.append(t['package-rank']);minns.append(min(t['package-rank'],t[best]));leaders[best]+=1
    for m in (best,'package-rank'):resolved &= t[m]>=1000 or (g[m][1]>=16 and g[m][0]>=20000)
    pairs.append(dict(language='cpp',source='taxi',w=w,stage=arm,worker=worker,id=group,fastest=best,candidate_ns=f'{float(t["package-rank"]):.3f}',fastest_ns=f'{float(t[best]):.3f}',fraction=f'{float(ratio):.8f}'))
   med=statistics.median(rs);wins=sum(z<1 for z in rs);arms.append(wins==8 and med<=Fraction(9,10) and resolved)
   data=[('groups',8),('fraction',f'{float(med):.8f}'),('wins',wins),('min_fraction',f'{float(min(rs)):.8f}'),('max_fraction',f'{float(max(rs)):.8f}'),('min_ns',f'{float(min(minns)):.2f}'),('candidate_ns',f'{float(statistics.median(ts)):.2f}'),('fastest','|'.join(f'{m}={leaders[m]}' for m in sorted(leaders))),('resolved',int(resolved))]
   r.update({f'{arm}_{k}':v for k,v in data})
  r['worker_pass']=int(all(arms));groups.append(r);gates.append(all(arms))
 for r in groups:r['external_pass']=int(all(gates));r['three_panel_pass']=int(all(gates) and all(z[w] for z in prior));rows.append(r)
for n,data in [('summary.csv',rows),('paired.csv',pairs)]:
 with (a.out/n).open('w',newline='') as f:wr=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');wr.writeheader();wr.writerows(data)
for r in rows:print(*(r[k] for k in ['w','worker','discovery_fraction','confirmation_fraction','discovery_wins','confirmation_wins','three_panel_pass']))
