import csv,sys
from collections import defaultdict
from pathlib import Path
from statistics import median
d=Path(sys.argv[1]);data=defaultdict(dict)
for w in (41,73):
    with (d/f'worker-{w}.csv').open() as f:
        for r in csv.DictReader(f):
            assert r['worker']==str(w) and r['correct']=='yes' and int(r['calls'])>=6 and int(r['elapsed_ns'])>=4_000_000
            data[(r['fixture'],w)][r['method']]=int(r['elapsed_ns'])/int(r['calls'])
assert len(data)==42 and all(len(v)==10 for v in data.values())
panels=['rank-scatter','rank-groups','rank-oneside']
rows=[];roll=defaultdict(list)
for (fixture,worker),r in sorted(data.items()):
    controls=set(r)-set(panels);best=min(controls,key=r.get)
    for m in panels:
        ratio=r[m]/r[best]
        rows.append((fixture,worker,m,best,r[m],r[best],ratio))
        key=('taxi' if fixture.startswith('taxi') else fixture,m)
        roll[key].append(ratio)
with (d/'paired.csv').open('w',newline='') as f:
    wr=csv.writer(f,lineterminator='\n');wr.writerow(['fixture','worker','candidate','fastest_independent','candidate_ns','control_ns','candidate_over_fastest']);wr.writerows(rows)
with (d/'summary.csv').open('w',newline='') as f:
    wr=csv.writer(f,lineterminator='\n');wr.writerow(['family','candidate','measurements','wins','median_ratio','minimum_ratio','maximum_ratio'])
    wr.writerows([k,m,len(r),sum(x<1 for x in r),median(r),min(r),max(r)] for (k,m),r in sorted(roll.items()))
