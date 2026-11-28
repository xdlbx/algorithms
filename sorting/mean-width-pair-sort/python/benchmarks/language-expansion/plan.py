"""Select the entire existing corpus, retain the source hashes, fix paired execution order."""
import csv, hashlib, itertools, random, sys
from pathlib import Path

METHODS=['mean-width-pair-sort','native','byte-radix','count-or-native']
source=Path(sys.argv[1]).resolve()
out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow(['family','n','rep','path','sha256','methods'])
groups={}
for r in csv.DictReader(source.open()):
    raw=source.parent/r['path']
    if not raw.exists() or hashlib.sha256(raw.read_bytes()).hexdigest()!=r['sha256']:
        raise ValueError(f'fixture hash mismatch for {raw}')
    groups.setdefault((r['family'],int(r['n'])),{})[int(r['rep'])]=r
items=[]
for key,rows in sorted(groups.items()):
    assert set(rows)==set(range(6))
    for rep,r in sorted(rows.items()):
        m=METHODS.copy()
        random.Random('/'.join([r['family'],r['n'],r['rep']])).shuffle(m)
        items.append((int(r['rep']),r['family'],int(r['n']),r,m))
# Warm all cells before measured cases, then interleave measured cell order by repeat.
for rep, group in itertools.groupby(sorted(items,key=lambda item:item[:3]),lambda item:item[0]):
    cases=list(group);random.Random(f'cases/{rep}').shuffle(cases)
    for _,_,_,r,methods in cases:
        out.writerow([r['family'],r['n'],r['rep'],r['path'],r['sha256'],'|'.join(methods)])
