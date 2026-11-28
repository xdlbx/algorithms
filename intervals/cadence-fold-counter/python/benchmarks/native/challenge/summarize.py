import csv, statistics
from collections import defaultdict, Counter
from fractions import Fraction
from pathlib import Path
root=Path(__file__).resolve().parent/'results'
measurements=defaultdict(lambda:defaultdict(dict))
for file in root.glob('*-*.csv'):
    lang,arm=file.stem.split('-')
    for r in csv.DictReader(file.open()):
        if r['rep']=='0':continue
        cell=(lang,r['family'],int(r['n']),int(r['w']),int(r['c']))
        measurements[cell][arm,int(r['rep'])][r['method']]=(int(r['elapsed_ns']),int(r['calls']))
rows=[]
for (lang,family,n,w,c),blocks in sorted(measurements.items()):
    for method in ('cadence-fold','record-peak','uniform-progression','drawdown-proof'):
        row=dict(language=lang,family=family,n=n,w=w,c=c,method=method)
        arms=[]
        for arm in ('discovery','confirmation'):
            bests=Counter();ratios=[];resolved=True;cand=[]
            for rep in range(1,7):
                obs=blocks[arm,rep];assert len(obs)==18
                times={m:Fraction(*pair) for m,pair in obs.items()}
                best=min(set(times)-{method},key=lambda m:(times[m],m));bests[best]+=1
                ratios.append(times[method]/times[best]);cand.append(times[method])
                for m in (best,method):
                    elapsed,calls=obs[m];resolved &= (times[m]>=1000 or calls>=16 and elapsed>=20000)
            md=statistics.median(ratios);wins=sum(r<1 for r in ratios)
            for field,val in [('fraction',f'{float(md):.6f}'),('min_fraction',f'{float(min(ratios)):.6f}'),('max_fraction',f'{float(max(ratios)):.6f}'),('wins',wins),('total',len(ratios)),('candidate_ns',f'{float(statistics.median(cand)):.2f}'),('resolved',int(resolved)),('fastest','|'.join(f'{m}={n}' for m,n in sorted(bests.items())))]:
                row[f'{arm}_{field}']=val
            arms.append(md<=Fraction(9,10) and wins==6 and resolved)
        row['pass_both']=int(all(arms));rows.append(row)
with (root/'summary.csv').open('w',newline='') as f:
    wr=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');wr.writeheader();wr.writerows(rows)
for r in rows:
    if r['pass_both'] or (r['language'],r['family'],r['n'],r['method']) in [('java','synthetic_shortfall',256,'cadence-fold'),('cpp','synthetic_cadence_breaks',2048,'record-peak')]:
        print(*(r[k] for k in ['language','family','n','method','pass_both','discovery_fraction','confirmation_fraction','discovery_wins','confirmation_wins','discovery_fastest','confirmation_fastest']))
