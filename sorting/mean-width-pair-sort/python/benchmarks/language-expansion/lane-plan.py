import csv,random,sys
from pathlib import Path
root=Path(__file__).resolve().parent
rows=list(csv.DictReader((root/'schedule.csv').open()))
out=csv.DictWriter(sys.stdout,fieldnames=rows[0],lineterminator='\n');out.writeheader()
for r in rows:
    methods=r['methods'].split('|')+['number-lane-mean-width']
    random.Random('/'.join(['lanes',r['family'],r['n'],r['rep']])).shuffle(methods)
    r['methods']='|'.join(methods);out.writerow(r)
