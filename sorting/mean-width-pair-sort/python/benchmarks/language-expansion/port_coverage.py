"""Summarize production-file LLVM and Node test-runner coverage reports."""
import csv,json,sys
from collections import Counter
from pathlib import Path

swift,js,out=map(Path,sys.argv[1:])
data=json.loads(swift.read_text())['data'][0]
assert {Path(f['filename']).name for f in data['files']}=={'MeanWidthPairSort.swift'}
rows=[]
def metric(language,scope,label,covered,total):
    rows.append([language,scope,label,covered,total,('%.2f'%(100*covered/total)) if total else ''])
for key,label in [('lines','instrumented lines'),('regions','regions'),('functions','functions'),('branches','branches')]:
    c=data['totals'][key]
    if key=='branches' and c['count']==0: rows.append(['Swift','MeanWidthPairSort.swift','branches unavailable','','',''])
    else: metric('Swift','MeanWidthPairSort.swift',label,c['covered'],c['count'])
counts=Counter();seen=set()
for block in js.read_text().split('end_of_record'):
    if 'SF:' not in block:continue
    pairs=[line.split(':',1) for line in block.splitlines() if ':' in line]
    name=Path(next(v for k,v in pairs if k=='SF')).name
    seen.add(name)
    for k,v in pairs:
        if k in ('LF','LH','BRF','BRH','FNF','FNH'):counts[k]+=int(v)
assert seen=={'index.mjs','mean-width-pair-sort.mjs','number-lane-sort.mjs'}
for label,h,t in [('V8 lines','LH','LF'),('V8 branches','BRH','BRF'),('V8 functions','FNH','FNF')]:
    metric('JavaScript','index.mjs and both implementations',label,counts[h],counts[t])
with out.open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(['language','scope','metric','covered','total','percent']);w.writerows(rows)
