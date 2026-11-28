"""Summarize paired timings without treating repeat batches as new inputs."""
import csv
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import median
import sys


def summarize(data, target):
    observations = defaultdict(lambda: defaultdict(list))
    for path in sorted(data.glob("*.csv")):
        with path.open(newline="") as f:
            for r in csv.DictReader(f):
                if "batch" not in r:
                    continue
                k = tuple(r[s] for s in ("mode","worker","source","w","stage","id"))
                trials = observations[k][r["method"]]
                trial = (int(r["batch"]), Fraction(int(r["elapsed_ns"]),int(r["calls"])), int(r["calls"]), int(r["elapsed_ns"]))
                if trial[0] in [v[0] for v in trials]:
                    raise ValueError((k,r["method"],"repeated batch"))
                trials.append(trial)
    cell = defaultdict(list)
    pairs = []
    for k, panel in sorted(observations.items()):
        if not all(len(b)==3 for b in panel.values()):
            continue
        ns = {m:sorted(b,key=lambda z:z[1])[1] for m,b in panel.items()}
        if "rank-pair" not in ns:
            continue
        method = min((m for m in ns if m!="rank-pair"),key=lambda m:ns[m][1])
        x=ns["rank-pair"]
        y=ns[method]
        resolved = all(z[1]>=1000 or (z[2]>=16 and z[3]>=20000) for z in [x,y])
        ratio=x[1]/y[1]
        pairs.append([*k,ratio.numerator,ratio.denominator,float(ratio),method,float(x[1]),float(y[1]),int(resolved)])
        cell[k[:-1]].append((ratio,method,float(x[1]),float(y[1]),resolved))
    target.mkdir(parents=True,exist_ok=True)
    with (target/"pairs.csv").open("w",newline="") as out:
        log=csv.writer(out)
        log.writerow("mode worker source w stage id numerator denominator fraction fastest candidate_ns fastest_ns resolved".split())
        log.writerows(pairs)
    with (target/"summary.csv").open("w",newline="") as out:
        log=csv.writer(out)
        log.writerow("mode worker source w stage groups wins fraction candidate_ns fastest_ns resolved pass fastest".split())
        for k, vals in sorted(cell.items()):
            ratio, choices, ns, bs, resolved=zip(*vals)
            ratio_m=median(ratio)
            wins=sum(x<1 for x in ratio)
            valid=len(vals)==8 and wins==8 and all(resolved) and ratio_m<=Fraction(9,10)
            log.writerow([*k,len(vals),wins,float(ratio_m),median(ns),median(bs),int(all(resolved)),int(valid),
                          "|".join(f"{m}={n}" for m,n in sorted(Counter(choices).items()))])


if __name__ == "__main__":
    summarize(Path(sys.argv[1]), Path(sys.argv[2]))
