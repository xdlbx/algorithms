"""Audit complete matched observations, paired comparisons, winners and medians."""
import argparse
import csv
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import median

PRIMARY = "rank16-special-skip"
SIBLINGS = {
    "rank-max", "rank-branch", "rank-tile", "rank-lanes4", "rank-lanes8",
    "rank-run-ends", "rank16", "rank16x8", "rank16x16", "rank16-vector",
    "rank16-skip", "rank16-special", PRIMARY,
}

def write(path, header, rows):
    with path.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header.split(","))
        writer.writerows(rows)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    out = parser.parse_args().out
    data = defaultdict(dict)
    calls = observations = 0
    for worker in "AB":
        for arm in ("discovery", "confirmation"):
            source = out / f"{worker}-{arm}.csv"
            with (out / f"{worker}-{arm}-schedule.csv").open() as f:
                schedule = {(r["source"],int(r["w"]),worker,arm,r["id"]): set(r["methods"].split("|")) for r in csv.DictReader(f)}
            with source.open() as f:
                for r in csv.DictReader(f):
                    key = r["source"],int(r["w"]),worker,arm,r["id"]
                    assert r["worker"] == worker and r["stage"] == arm and r["verified"] == "yes"
                    c,t = int(r["calls"]),int(r["elapsed_ns"])
                    assert c >= 5 and t >= 5_000_000 and r["method"] not in data[key]
                    data[key][r["method"]] = Fraction(t,c)
                    calls += c
                    observations += 1
            assert all(set(data[k]) == methods for k,methods in schedule.items())
    pairs = []
    roll = []
    for source,w in sorted({k[:2] for k in data}):
        for panel in ("independent","all-including-rank-variants"):
            part = []
            for worker in "AB":
                for arm in ("discovery","confirmation"):
                    groups = [(k,v) for k,v in data.items() if k[:4]==(source,w,worker,arm)]
                    assert len(groups)==8
                    rs = []
                    ct = []
                    leaders = Counter()
                    bt = []
                    for key,v in groups:
                        options = set(v) - (SIBLINGS if panel=="independent" else {PRIMARY})
                        best = min(options,key=v.get)
                        r = v[PRIMARY] / v[best]
                        rs.append(r)
                        leaders[best] += 1
                        ct.append(v[PRIMARY]); bt.append(v[best])
                        pairs.append((*key,panel,best,float(v[PRIMARY]),float(v[best]),float(r)))
                    wins = sum(x<1 for x in rs)
                    md = median(rs)
                    part.append((source,w,PRIMARY,panel,worker,arm,len(rs),wins,float(md),
                                 float(median(ct)),float(median(bt)),
                                 "|".join(f"{k}:{v}" for k,v in sorted(leaders.items())),
                                 int(wins==8 and md<=Fraction(9,10))))
            roll.extend([(*r,int(all(s[-1] for s in part))) for r in part])
    write(out/"summary.csv","source,w,candidate,panel,worker,stage,groups,wins,median_candidate_over_fastest,candidate_ns,fastest_ns,leaders,pass_arm,qualified",roll)
    write(out/"paired.csv","source,w,worker,stage,id,panel,fastest,candidate_ns,fastest_ns,candidate_over_fastest",pairs)
    print(observations,"observations;",calls,"verified timed histograms")
    for panel in ("independent","all-including-rank-variants"):
        print(panel, sorted({r[1] for r in roll if r[3]==panel and r[-1]}))
if __name__ == "__main__":
    main()
