import csv,json,sys,statistics
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from run import RANK
d=Path(sys.argv[1]);reports=[];chosen={}
for lang in ('cpp','java'):
 r=list(csv.DictReader((d/f'A-{lang}-discovery.csv').open()));cand=RANK.copy()
 if lang=='java':cand-={'rank-repair16','rank-repair32','rank-stream8','rank-islands'}
 by=defaultdict(dict);results=defaultdict(list)
 for e in r:by[e['id'],e['w']][e['method']]=Fraction(int(e['elapsed_ns']),int(e['calls']))
 assert len(by)==24
 for methods in by.values():
  ref=min(methods[m] for m in cand)
  for m in cand:results[m].append(methods[m]/ref)
 scores={m:statistics.median(values) for m,values in results.items()};chosen[lang]=min(scores,key=lambda m:(scores[m],m))
 reports.extend(dict(language=lang,method=m,median_fraction=f'{float(scores[m]):.8f}',chosen=int(m==chosen[lang])) for m in sorted(scores))
with (d/'training-scores.csv').open('w',newline='') as f:o=csv.DictWriter(f,fieldnames=reports[0],lineterminator='\n');o.writeheader();o.writerows(reports)
(d/'selection.json').write_text(json.dumps(chosen,indent=2)+'\n');print(chosen)
