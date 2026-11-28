"""Build the two drivers and prepare a deterministic full method schedule."""
import argparse, csv, hashlib, importlib.util, os, random, shlex, struct, subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=Path(os.getenv("ALGORITHMS_ROOT",str(HERE.parents[2]/"work/gate-audit/go-main")))
PUBLIC=REPO/"intervals/phase-window-counter/python/benchmarks/public-workloads"
spec=importlib.util.spec_from_file_location("public_fixture",PUBLIC/"fixtures.py")
pub=importlib.util.module_from_spec(spec);spec.loader.exec_module(pub)
METHODS=pub.METHODS+["word-mask","no-fold-union","cadence-fold","record-peak","paired-probe"]
JAVA=Path(os.environ.get("JAVA_HOME",str(HERE.parents[1]/"langtools/jdk/Contents/Home")))
def build():
    b=HERE/"build";classes=b/"classes";classes.mkdir(parents=True,exist_ok=True)
    anchor=REPO/"intervals/anchor-mask-counter/java";phase=REPO/"intervals/phase-window-counter/java"
    java=(anchor/"benchmarks/AnchorBench.java").read_text()
    i=java.index("Map.of("); j=java.index(");",i)
    import re
    pairs=re.findall(r'"([^"]+)",\s*([\w:]+)',java[i:j])+[
        ("early-proof","EarlyProof::count"),("separated","EarlyProof::separated"),("crowded","EarlyProof::crowded"),
        ("word-mask","Cadence::word"),("no-fold-union","Cadence::nofold"),("cadence-fold","Cadence::count"),
        ("record-peak","Cadence::peaks"),("paired-probe","Cadence::probe")]
    assert len(pairs)==len(METHODS)==16
    (b/"AnchorBench.java").write_text(java[:i]+"Map.ofEntries("+",".join(f'Map.entry("{k}",{v})' for k,v in pairs)+java[j:])
    combined=[anchor/"AnchorMaskCounter.java",phase/"PhaseWindowCounter.java",phase/"PhaseBench.java",anchor/"benchmarks/Projected.java",
              phase.parent/"python/benchmarks/release-qualification/interval-confirm/WarmService.java",PUBLIC/"controls/EarlyProof.java",
              b/"AnchorBench.java",HERE/"Cadence.java",HERE/"Verify.java"]
    subprocess.run([JAVA/"bin/javac","-d",classes,*combined],check=True)
    for exe in ("bench","verify"):
        subprocess.run([os.getenv("CXX","clang++"),"-std=c++20","-O3","-march=native",HERE/(exe+".cpp"),"-o",b/exe],check=True)
def synth(fam,n,r):
    if fam=="separated":w,c=64,1; gaps=[r.randrange(w,3*w) for _ in range(n-1)]
    elif fam=="shortfall":w,c=n+67,1; gaps=[w-1]*(n-1)
    elif fam=="cadence_breaks":
        w,c=257,1;gaps=[w+r.randrange(1,35) if i%37==0 else w-r.randrange(0,3) for i in range(1,n)]
    elif fam=="obstructed":
        w,c=59,1;gaps=[r.randrange(w+1,3*w) if i%4==0 else w-r.randrange(1,10) for i in range(1,n)]
    elif fam=="duplicates":
        w,c=61,2;gaps=[0,0]+[r.randrange(1,100) for _ in range(n-3)]
    else:
        w,c=223,3;gaps=[r.randrange(1,140) for _ in range(n-1)]
    vals=[r.randrange(10**6)+(1<<63)*r.randrange(2)]
    for d in gaps:vals.append(vals[-1]+d)
    return w,c,vals
def schedule():
    data=HERE/"fixtures";pub.generate(PUBLIC/"sampled-seconds.csv",data)
    for arm in ("warm","discovery","confirmation"):
        d=data/arm;path=d/"schedule.csv"
        old=list(csv.DictReader(path.open()))
        rows=[]
        for rep in range(7):
            block=[r for r in old if int(r["rep"])==rep]
            for n in (256,2048):
                for fam in ("separated","shortfall","cadence_breaks","obstructed","duplicates","irregular"):
                    nonce={"warm":"4fd58012","discovery":"5e4abad9","confirmation":"3f3b52f8"}[arm]
                    r=random.Random(f"cadence/public-contrast/{nonce}/{rep}/{fam}/{n}")
                    w,c,keys=synth(fam,n,r); raw=struct.pack(f"<{n}Q",*keys);name=f"{fam}-{n}-{rep}.u64le"
                    (d/name).write_bytes(raw)
                    block.append(dict(family="synthetic_"+fam,n=n,w=w,c=c,rep=rep,path=name,sha256=hashlib.sha256(raw).hexdigest(),expected=pub.occupancy(keys,w,c)))
            for r in block:
                names=METHODS[:];random.Random(f"cadence/native/{arm}/{r['family']}/{r['n']}/{rep}").shuffle(names)
                r["methods"]="|".join(names)
            random.Random(f"cadence/order/{arm}/{rep}").shuffle(block);rows.extend(block)
        with path.open("w",newline="") as f:
            out=csv.DictWriter(f,fieldnames=pub.COLUMNS,lineterminator="\n");out.writeheader();out.writerows(rows)
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("step",choices=["build","fixtures"]);args=ap.parse_args()
    (build if args.step=="build" else schedule)()
