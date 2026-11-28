import csv,statistics
from fractions import Fraction
from collections import defaultdict,Counter
from pathlib import Path
D=Path(__file__).resolve().parent/'results'
data=defaultdict(dict)
for file in D.glob('*-*-*.csv'):
    worker,lang,stage=file.stem.split('-')
    for r in csv.DictReader(file.open()):
        if r['rep']=='0':continue
        k=(lang,r['family'],int(r['n']),int(r['w']))
        v=data[k].setdefault((worker,stage,r['id']),{})
        if r['method'] in v:raise ValueError('duplicate')
        v[r['method']]=(int(r['elapsed_ns']),int(r['calls']))
rows=[];paired=[]
for (lang,fam,n,w),blocks in sorted(data.items()):
    for name in ('rank-hit','aligned-prune','threshold-windows','component-prune','sliding-envelope','certified-profile','event-sweep','static-hist','unpruned'):
        start=len(rows);passed=[]
        for worker in ('A','B'):
            row=dict(language=lang,family=fam,n=n,w=w,method=name,worker=worker);stages=[]
            for arm in ('discovery','confirmation'):
                rs=[];z=[];resolved=True;leaders=Counter()
                for (a,b,group),v in sorted(blocks.items()):
                    if (a,b)!=(worker,arm):continue
                    assert len(v)==(10 if w*n<=12000000 else 9)
                    ts={m:Fraction(*pair) for m,pair in v.items()}
                    best=min(set(ts)-{name},key=lambda m:(ts[m],m));f=ts[name]/ts[best];rs.append(f);z.append(ts[name]);leaders[best]+=1
                    for m in (best,name):
                        total,calls=v[m];resolved &= ts[m]>=1000 or calls>=16 and total>=20000
                    paired.append(dict(language=lang,family=fam,n=n,w=w,method=name,worker=worker,stage=arm,id=group,fastest=best,candidate_ns=f'{float(ts[name]):.3f}',baseline_ns=f'{float(ts[best]):.3f}',fraction=f'{float(f):.7f}'))
                d=statistics.median(rs);wins=sum(r<1 for r in rs)
                req=8 if fam in ('google','taxi','cluster','nyc','google-cluster','nyc-taxi') else 6
                if len(rs)!=req:raise ValueError((fam,len(rs),req))
                for field,val in [('groups',len(rs)),('wins',wins),('fraction',f'{float(d):.6f}'),('min',f'{float(min(rs)):.6f}'),('max',f'{float(max(rs)):.6f}'),('candidate_ns',f'{float(statistics.median(z)):.2f}'),('resolved',int(resolved)),('fastest','|'.join(f'{m}={k}' for m,k in sorted(leaders.items())))]:row[f'{arm}_{field}']=val
                stages.append(wins==req and d<=Fraction(9,10) and resolved)
            row['pass_worker']=int(all(stages));passed.append(all(stages));rows.append(row)
        for r in rows[start:]:r['pass_both']=int(all(passed))
for file,items in [('summary.csv',rows),('pairs.csv',paired)]:
    with (D/file).open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=items[0],lineterminator='\n');wr.writeheader();wr.writerows(items)
