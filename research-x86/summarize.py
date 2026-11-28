"""Recompute every date pairing, per-arm admissibility and matched timing variation."""
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import median
from study import WIDTH, PANEL, ROUNDS, read, write_csv
import sys

def number(x):
    return f"{float(x):.9f}"

def summarize(out):
    pairs=[]; summary=[]
    for worker in ("A","B"):
        timed=read(out/worker/"timings.csv")
        scheduled=read(out/worker/"schedule.csv")
        assert len(timed)==len(scheduled)==sum(map(len,PANEL.values()))*16*ROUNDS
        grouped=defaultdict(dict)
        for observation,order in zip(timed,scheduled):
            assert all(observation[k]==v for k,v in order.items())
            assert observation["verified"]=="1"
            m=observation["method"];lang=observation["language"]
            assert m in PANEL[lang] and int(observation["w"])==WIDTH[lang]
            ns,calls=int(observation["elapsed_ns"]),int(observation["calls"])
            assert ns>=5000000 and calls>=8
            group=grouped[lang,observation["stage"],observation["id"]].setdefault(m,{})
            rep=int(observation["round"]);assert rep not in group
            group[rep]=Fraction(ns,calls)
        dates=defaultdict(list)
        for (lang,arm,source_id),methods in sorted(grouped.items()):
            assert set(methods)==set(PANEL[lang]) and all(set(d)=={1,2,3} for d in methods.values())
            middle={m:median(rs.values()) for m,rs in methods.items()}
            fastest=min((m for m in middle if m!="package-rank"),key=lambda m:(middle[m],m))
            ratio=middle["package-rank"]/middle[fastest]
            repeats=[methods["package-rank"][r]/methods[fastest][r] for r in (1,2,3)]
            pairs.append(dict(worker=worker,language=lang,w=WIDTH[lang],stage=arm,id=source_id,fastest=fastest,
                              candidate_ns=number(middle["package-rank"]),fastest_ns=number(middle[fastest]),
                              fraction=number(ratio),min_round_fraction=number(min(repeats)),max_round_fraction=number(max(repeats))))
            dates[lang,arm].append((ratio,fastest))
        for (lang,arm),results in sorted(dates.items()):
            assert len(results)==8
            fractions=sorted(r for r,_ in results)
            leaders=Counter(m for _,m in results)
            med=median(fractions);wins=sum(r<1 for r in fractions)
            summary.append(dict(worker=worker,language=lang,w=WIDTH[lang],stage=arm,dates=8,wins=wins,median_fraction=number(med),
                    min_fraction=number(fractions[0]),max_fraction=number(fractions[-1]),order2=number(fractions[1]),order7=number(fractions[-2]),
                    arm_pass=int(wins==8 and med<=Fraction(9,10)),fastest_counts="|".join(f"{m}={n}" for m,n in sorted(leaders.items()))))
    write_csv(out/"pairs.csv",pairs);write_csv(out/"summary.csv",summary)
    for r in summary:print(r)
if __name__=="__main__":summarize(Path(sys.argv[1]))
