"""Summarize NAS key replays, keeping untimed-for-ranking validation rows separate."""
from collections import Counter, defaultdict
import csv
import sys
from fractions import Fraction
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]) if len(sys.argv)>1 else HERE / "results"
CANDIDATES = {"exact-slot-sort","one-spill-sort","twin-bucket-sort","any-spacing-pair-sort","mean-width-pair-sort","mean-width-native-binding"}


def write(path, rows):
    with path.open("w",newline="") as out:
        writer=csv.DictWriter(out,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader();writer.writerows(rows)


def main():
    summaries=[];coverage=[]
    for lang in ("java","rust","go","python","ruby"):
        data=list(csv.DictReader((ROOT/(lang+".csv")).open()))
        block=defaultdict(lambda:defaultdict(dict))
        for r in data:
            assert r["verified"]=="yes"
            group=block[r["family"]][r["method"]]
            rep=int(r["rep"])
            assert rep not in group
            group[rep]=(int(r["elapsed_ns"]),r["route"])
        assert len(block)==20
        by_method={}
        for family, methods in sorted(block.items()):
            timed=family.endswith("-10")
            required=set(range(6)) if timed else {0}
            assert all(set(r)==required for r in methods.values())
            for name in methods:
                by_method[name]=by_method.get(name,0)+len(methods[name])
            if not timed:continue
            for name in sorted(CANDIDATES&set(methods)):
                obs=methods[name];others=set(methods)-{name};controls=others-CANDIDATES
                ratios=[];ex=[];winner=Counter();routes=Counter()
                for i in range(1,6):
                    w=min(others,key=lambda m:(methods[m][i][0],m));winner[w]+=1
                    ratios.append(Fraction(obs[i][0],methods[w][i][0]))
                    ex.append(Fraction(obs[i][0],min(methods[m][i][0] for m in controls)))
                    routes[obs[i][1]]+=1
                summaries.append(dict(language=lang,workload=family,candidate=name,repeats=5,
                    route="|".join(f"{k}:{v}" for k,v in sorted(routes.items())),
                    candidate_median_ns=median(obs[i][0] for i in range(1,6)),
                    fastest_each_repeat="|".join(f"{k}:{v}" for k,v in winner.most_common()),
                    median_time_fraction=f"{float(median(ratios)):.8f}",
                    min_fraction=f"{float(min(ratios)):.8f}",max_fraction=f"{float(max(ratios)):.8f}",
                    median_fraction_vs_external=f"{float(median(ex)):.8f}",
                    all_faster=int(max(ratios)<1),material_time=int(median(ratios)<=Fraction(9,10)),
                    active_fast_route=int(set(routes)<={"pairs","placed","repaired"})))
        for name,n in sorted(by_method.items()):
            assert n==30
            coverage.append(dict(language=lang,method=name,input_snapshots=20,
                correctness_or_warmup=20,measured_repeats=10,full_sequence_checks=n))
    write(ROOT/"summary.csv",summaries);write(ROOT/"coverage.csv",coverage)


if __name__=="__main__":main()
