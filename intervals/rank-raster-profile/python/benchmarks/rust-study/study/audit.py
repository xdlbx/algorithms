"""Audit timings, oracle strings, permutations, fixture hashes and threshold decisions."""
import argparse,csv,hashlib,json,sys
from pathlib import Path
from collections import Counter
from summarize import main as summarize

def rows(path):
    with path.open() as file:
        return list(csv.DictReader(file))

def run(corpus,out,registry):
    methods=json.loads(registry.read_text())["roles"]
    manifest=rows(corpus/"manifest.csv")
    oracle={tuple(r[k] for k in ("stage","source","id","n","w")):r["profile"] for r in rows(corpus/"answers.csv")}
    total=measured=0
    for r in manifest:
        key=tuple(r[k] for k in ("stage","source","id","n","w"))
        assert key in oracle
        raw=(corpus/r["path"]).read_bytes()
        assert len(raw)==8*int(r["n"]) and hashlib.sha256(raw).hexdigest()==r["sha256"]
    assert len(oracle)==len(manifest)==64
    for worker in "AB":
        for arm in ("discovery","confirmation"):
            by_id={(r["id"],r["w"]):r for r in manifest if r["stage"]==arm}
            schedules=rows(out/f"{worker}-{arm}-schedule.csv")
            assert len(schedules)==len(by_id)==32
            expected={}
            for s in schedules:
                r=by_id[(s["id"],s["w"])]
                key=tuple(r[k] for k in ("stage","source","id","n","w"))
                assert s["sha256"]==r["sha256"] and s["expected"]==oracle[key]
                m=s["methods"].split("|")
                eligible=set(methods)
                if int(r["w"])*int(r["n"])>4_000_000:eligible.remove("physical")
                assert len(m)==len(set(m)) and set(m)==eligible
                for method in m:expected[(s["id"],s["w"],method)]=(key,r["sha256"],oracle[key])
            for m in rows(out/f"{worker}-{arm}.csv"):
                key,sha,answer=expected.pop((m["id"],m["w"],m["method"]))
                assert tuple(m[k] for k in ("stage","source","id","n","w"))==key
                assert m["sha256"]==sha and m["profile"]==answer and m["worker"]==worker and m["verified"]=="yes"
                c=int(m["calls"]);assert c>=5 and int(m["elapsed_ns"])>=5_000_000
                total+=1;measured+=c
            assert not expected
    print(f"{len(oracle)} independently checked queries; {total} aggregate observations; {measured} measured verified calls")
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for name in ("corpus","out","registry"):parser.add_argument(name,type=Path)
    args=parser.parse_args()
    run(args.corpus,args.out,args.registry)
