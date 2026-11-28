import csv,sys,statistics
from pathlib import Path
from collections import defaultdict
from fractions import Fraction
p=Path(sys.argv[1]); cases=defaultdict(dict)
for f in p.glob('?-*.csv'):
 for r in csv.DictReader(f.open()):
  key=tuple(r[k] for k in ('algorithm','source','stage','id','n','w','c','worker','language'));v=cases[key]
  if r['method'] in v:raise ValueError(('duplicate',key))
  v[r['method']]=Fraction(int(r['elapsed_ns']),int(r['calls']))
groups=defaultdict(list)
for (alg,source,stage,id,n,w,c,worker,lang),m in sorted(cases.items()):
 assert set(m)=={'package','frozen'}
 groups[alg,source,stage,n,w,c,worker,lang].append(m['package']/m['frozen'])
with (p/'summary.csv').open('w',newline='') as f:
 o=csv.writer(f,lineterminator='\n');o.writerow('algorithm,source,stage,n,w,c,worker,language,groups,median_package_fraction,min_package_fraction,max_package_fraction'.split(','))
 for k,rs in sorted(groups.items()):o.writerow([*k,len(rs),*(f'{float(fn(rs)):.6f}' for fn in (statistics.median,min,max))])
for a in ('cadence','peak'):
 for lang in ('cpp','java'):
  rs=[v['package']/v['frozen'] for k,v in cases.items() if k[0]==a and k[-1]==lang];print(a,lang,len(rs),f'{float(statistics.median(rs)):.4f}')
