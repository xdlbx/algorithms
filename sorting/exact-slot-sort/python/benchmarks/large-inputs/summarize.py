"""Create the complete median, paired-time, and route tables for the million-key study."""
from collections import Counter, defaultdict
import csv
from pathlib import Path
from statistics import median
import sys
from generate import FAMILIES,N

HERE=Path(__file__).resolve().parent
LANGS=("java","rust","python","ruby")
CANDIDATES=("dyadic-strict","dyadic-one-spill","dyadic-pair-buckets","spacing-pair-sort","mean-width-pair-sort")
PANELS={"java":12,"rust":10,"python":14,"ruby":10}


def write(path,rows):
    with path.open("w",newline="") as f:
        out=csv.DictWriter(f,fieldnames=rows[0].keys())
        out.writeheader()
        out.writerows(rows)


def summarize(raw,dest):
    dest.mkdir(parents=True,exist_ok=True)
    methods,comparisons,routes=[],[],[]
    for lang in LANGS:
        with (raw/f"{lang}.csv").open() as f:
            inputs=list(csv.DictReader(f))
        assert len(inputs)==len(FAMILIES)*3*PANELS[lang]
        samples=defaultdict(dict)
        decisions=defaultdict(Counter)
        for row in inputs:
            family,m,rep=row["family"],row["method"],int(row["rep"])
            assert family in FAMILIES and rep in (1,2,3) and row["language"]==lang and int(row["n"])==N
            assert row.get("verified","yes")=="yes" and rep not in samples[family,m]
            samples[family,m][rep]=int(row["elapsed_ns"])/N
            decisions[family,m][row["route"]]+=1
        for fam in FAMILIES:
            times={m:v for (f,m),v in samples.items() if f==fam}
            assert len(times)==PANELS[lang] and all(set(v)=={1,2,3} for v in times.values())
            med={m:median(v.values()) for m,v in times.items()}
            typed=[m for m in times if m not in CANDIDATES and m.endswith("-native")]
            matched=[m for m in times if m not in CANDIDATES and m not in typed]
            best=min(matched,key=med.get)
            tb=min(typed,key=med.get) if typed else ""
            for m in CANDIDATES:
                ratios=[times[best][i]/times[m][i] for i in (1,2,3)]
                observed=decisions[fam,m]
                comparisons.append(dict(language=lang,family=fam,n=N,method=m,candidate_ns=med[m],
                    baseline=best,baseline_ns=med[best],ratio=med[best]/med[m],
                    paired_min=min(ratios),paired_median=median(ratios),paired_max=max(ratios),
                    typed=tb,typed_ns=med[tb] if tb else "",route=" / ".join(sorted(observed)),
                    fast_path_count=sum(v for route,v in observed.items() if route in ("placed","pairs","repaired","trivial")),
                    measured_count=3))
            for m in sorted(times):
                methods.append(dict(language=lang,family=fam,n=N,method=m,reps=3,
                    contract="typed_array" if m in typed else "ordinary_mutable_input",
                    median_ns_per_key=med[m],min_ns_per_key=min(times[m].values()),max_ns_per_key=max(times[m].values())))
                for route,num in sorted(decisions[fam,m].items()):
                    routes.append(dict(language=lang,family=fam,method=m,route=route,count=num,total=3,fraction=num/3))
    write(dest/"comparison.csv",comparisons)
    write(dest/"method-summary.csv",methods)
    write(dest/"route-counts.csv",routes)


if __name__=="__main__":
    summarize(Path(sys.argv[1]) if len(sys.argv)>1 else HERE/"raw",
              Path(sys.argv[2]) if len(sys.argv)>2 else HERE)
