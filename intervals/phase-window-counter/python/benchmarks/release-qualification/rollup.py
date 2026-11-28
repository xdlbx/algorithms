"""Reaudit interval counter comparisons from raw times without importing study code."""
import argparse
import csv
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import median

LANGUAGES=("python","java","rust","ruby")
HERE=Path(__file__).resolve().parent

def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))

def fractional(ns,calls):
    return Fraction(int(ns),int(calls))

def write(path,rows):
    with path.open("w",newline="") as out:
        wr=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
        wr.writeheader();wr.writerows(rows)

def fnum(v):
    return None if v is None else f"{float(v):.9f}"

def audit_cells(area,language,design,candidate):
    original=design=="phase-original"
    source=area/language/("timings.csv" if original else "benchmarks/timings.csv")
    samples=defaultdict(lambda:defaultdict(dict))
    identities={}
    rows=read(source)
    for r in rows:
        assert r["language"].lower()==language
        rep=int(r["rep"])
        if rep==0:continue
        key=r["family"],int(r["n"]),int(r["w"]),int(r["c"])
        result_key=(key,rep);result=int(r["result"])
        assert identities.setdefault(result_key,result)==result
        data=samples[key][r["method"]]
        assert rep not in data
        elapsed=int(r["elapsed_ns"]);calls=int(r.get("calls",1))
        assert elapsed>=0 and calls>0
        data[rep]=(fractional(elapsed,calls),elapsed)
    for (family,n,w,c),controls in sorted(samples.items()):
        cand=controls.pop(candidate);reps=set(cand)
        assert reps==set(range(1,5 if original else 6))
        assert controls and all(set(ss)==reps for ss in controls.values())
        quickest=min(controls,key=lambda m:(median(t for t,_ in controls[m].values()),m))
        ctrl=controls[quickest]
        cand_med=median(cand[i][0] for i in reps);base_med=median(ctrl[i][0] for i in reps)
        zero=any(cand[i][0]==0 for i in reps)
        sensitive=(False if original else min(cand_med,base_med)<1000 or
                   min(elapsed for ss in (cand,ctrl) for _,elapsed in ss.values())<50000)
        ratios=[] if zero else [ctrl[i][0]/cand[i][0] for i in reps]
        oracle=[] if zero else [min(values[i][0] for values in controls.values())/cand[i][0] for i in reps]
        row=dict(panel=design,candidate=candidate,language=language,family=family,n=n,w=w,c=c,pairs=len(reps),
                 controls="|".join(sorted(controls)),best_control=quickest,candidate_median_ns=fnum(cand_med),
                 control_median_ns=fnum(base_med),paired_median=fnum(median(ratios)) if ratios else "",
                 paired_min=fnum(min(ratios)) if ratios else "",paired_max=fnum(max(ratios)) if ratios else "",
                 min_ratio_vs_each_fixture_fastest=fnum(min(oracle)) if oracle else "",
                 median_ratio_vs_each_fixture_fastest=fnum(median(oracle)) if oracle else "",
                 pairwise_wins_vs_best=sum(ctrl[i][0]>cand[i][0] for i in reps),
                 pairwise_wins_vs_every_control=sum(all(v[i][0]>cand[i][0] for v in controls.values()) for i in reps),
                 zero_timer=zero,paper_short_call=sensitive)
        yield row

def main(repo):
    p=repo/"intervals/phase-window-counter";a=repo/"intervals/anchor-mask-counter"
    panels=[("phase-original",p,"phase-window-counter"),("anchor-primary",a,"anchor-mask"),
            ("anchor-holes",a/"python/benchmarks/interior-holes","anchor-mask"),
            ("anchor-primary-reindexed",a,"phase-window"),("anchor-holes-reindexed",a/"python/benchmarks/interior-holes","phase-window")]
    groups=[]
    for name,loc,candidate in panels:
        for language in LANGUAGES:
            groups.extend(audit_cells(loc,language,name,candidate))
    write(HERE/"paired-cells.csv",groups)
    summaries=[]
    for name,_,candidate in panels:
        for lg in LANGUAGES:
            rows=[r for r in groups if r['panel']==name and r['language']==lg]
            assert len(rows)==(24 if name=='phase-original' else 8 if 'holes' in name else 28)
            ok=[r for r in rows if not r['zero_timer'] and not r['paper_short_call']]
            allwins=[r for r in ok if r['pairwise_wins_vs_every_control']==r['pairs']]
            strongest=max(allwins,key=lambda r:float(r['min_ratio_vs_each_fixture_fastest']),default=None)
            summaries.append(dict(panel=name,candidate=candidate,language=lg,cells=len(rows),timing_resolved=len(ok),
                median_wins=sum(float(r['paired_median'])>1 for r in ok),
                all_reps_vs_fastest_median=sum(r['pairwise_wins_vs_best']==r['pairs'] for r in ok),
                all_reps_vs_every_control=len(allwins),
                strongest_all_controls_floor=None if not strongest else strongest['min_ratio_vs_each_fixture_fastest'],
                witness=None if not strongest else f"{strongest['family']}/{strongest['n']}",
                comparator=None if not strongest else strongest['best_control']))
    write(HERE/"languages.csv",summaries)
    for r in summaries:
        print(r['panel'],r['language'],r['timing_resolved'],r['median_wins'],r['all_reps_vs_fastest_median'],r['all_reps_vs_every_control'],r['witness'],r['strongest_all_controls_floor'])
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('repo',type=Path)
    main(parser.parse_args().repo)
