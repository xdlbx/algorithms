"""Create two independently randomized process schedules using the public custodian's input and answer files."""
import argparse,csv,hashlib,random,shutil,struct
from collections import defaultdict
from pathlib import Path
from prepare import HERE,METHODS,pub

def read(path):return list(csv.DictReader(path.open()))
def write(path,rows):
    with path.open("w",newline="") as f:
        wr=csv.DictWriter(f,fieldnames=pub.COLUMNS,lineterminator="\n");wr.writeheader();wr.writerows(rows)
def main():
    p=argparse.ArgumentParser();p.add_argument("fixtures",type=Path);p.add_argument("answers",type=Path);p.add_argument("dest",type=Path);p.add_argument("--worker",choices=("A","B"),required=True)
    a=p.parse_args();record=read(a.fixtures/"manifest.csv")
    def key(r):return tuple(r[k] for k in ("source","stage","id","n","w","c"))
    expected={key(r):r["expected"] for r in read(a.answers)}
    if set(expected)!={key(r) for r in record}:raise ValueError("oracle/manifest mismatch")
    for arm in ("discovery","confirmation"):
        d=a.dest/arm;d.mkdir(exist_ok=True,parents=True)
        groups=defaultdict(list)
        for r in record:
            if r["stage"]==arm:groups[(r["source"],int(r["n"]),int(r["w"]),int(r["c"]))].append(r)
        waves=defaultdict(list)
        for (src,n,w,c),subset in sorted(groups.items()):
            family=f'{src}_short_{w}_{c}' if src=='meter' and n!=256 else f'{src}_{w}_{c}'
            subset=sorted(subset,key=lambda r:r["id"])
            warmname=f"warm-{src}-{n}-{w}-{c}.u64le"
            # Width and capacity match the heldout workload. Warmup values are synthetic.
            rng=random.Random(f"native/cadence/arm-warm/{src}/{w}/{c}")
            keys=[];t=1000000
            for i in range(n):
                t+=rng.randrange(max(1,w//c//2),max(2,w//c*2));keys.append(t)
            raw=struct.pack(f"<{n}Q",*keys);(d/warmname).write_bytes(raw)
            cases=[(warmname,hashlib.sha256(raw).hexdigest(),pub.occupancy(keys,w,c))]
            for r in subset:
                name=Path(r["path"]).name
                shutil.copyfile(a.fixtures/r["path"],d/name)
                if hashlib.sha256((d/name).read_bytes()).hexdigest()!=r["sha256"]:raise ValueError("modified fixture")
                cases.append((name,r["sha256"],expected[key(r)]))
            for rep,(name,digest,answer) in enumerate(cases):
                methods=METHODS.copy();random.Random(f"holdout-20261127/worker{a.worker}/{arm}/{src}/{n}/{w}/{c}/{rep}").shuffle(methods)
                waves[rep].append(dict(family=family,n=n,w=w,c=c,rep=rep,path=name,sha256=digest,expected=answer,methods="|".join(methods)))
        rows=[]
        for rep,items in sorted(waves.items()):
            random.Random(f"holdout-20261127/worker{a.worker}/wave/{arm}/{rep}").shuffle(items);rows.extend(items)
        write(d/"schedule.csv",rows)
if __name__=="__main__":main()
