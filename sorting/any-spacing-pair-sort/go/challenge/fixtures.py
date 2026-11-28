"""Create full-width unsigned arrays from two seed namespaces unused by the source study."""
import argparse,csv,hashlib,random,struct
from pathlib import Path

here=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('destination',type=Path)
dest=parser.parse_args().destination.resolve()
dest.mkdir(parents=True,exist_ok=True)
source=here.parents[2]/'exact-slot-sort/go/study'
previous=set()
for fname in ('timings.csv','confirmation-timings.csv'):
    with (source/fname).open() as f:
        previous.update(r['sha256'] for r in csv.DictReader(f))
expected=[]
for panel in ('screen','confirmation'):
    for n in (4096,65536):
        for rep in range(13):
            seed=hashlib.sha256(f'go-independent-specialist-rivals-v1/{panel}/{n}/{rep}'.encode()).digest()
            rng=random.Random(int.from_bytes(seed,'big'))
            origin=(0x82ac000000000000//40)*40+5
            keys=[origin+5*i+rng.randrange(5) for i in range(n)]
            keys[:3]=[origin+3,origin+5,origin+10]
            rng.shuffle(keys)
            raw=struct.pack(f'<{n}Q',*keys)
            sha=hashlib.sha256(raw).hexdigest()
            assert sha not in previous;previous.add(sha)
            file=f'{panel}-{n}-{rep}.u64le'
            (dest/file).write_bytes(raw)
            expected.append([panel,n,rep,file,sha,min(keys),max(keys),len(set(keys))])
with (dest/'fixtures.csv').open('w',newline='') as f:
    out=csv.writer(f)
    out.writerow(['panel','n','seed','path','sha256','min','max','distinct']);out.writerows(expected)
