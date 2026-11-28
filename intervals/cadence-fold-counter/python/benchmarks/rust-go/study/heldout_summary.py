"""Keep incomplete public panels explicit and test both complete worker pairs."""
import argparse,csv,statistics
from collections import defaultdict,Counter
from fractions import Fraction
from pathlib import Path
def main():
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);a=p.parse_args()
    data=defaultdict(dict)
    for worker in ("A","B"):
        for path in sorted((a.root/worker/"results").glob("*.csv")):
            if path.name=="summary.csv":continue
            lang,arm=path.stem.split("-")
            for r in csv.DictReader(path.open()):
                if int(r["rep"])==0:continue
                key=(lang,r["family"],int(r["n"]),int(r["w"]),int(r["c"]))
                cell=data[key].setdefault((worker,arm,int(r["rep"])),{})
                fn=r["method"];calls=int(r["calls"]);total=int(r["elapsed_ns"])
                if fn in cell:raise ValueError("duplicate method")
                cell[fn]=(Fraction(total,calls),calls,total)
    rows=[];duels=[]
    for k,observations in sorted(data.items()):
        lang,family,n,w,c=k
        required=6 if family.startswith("meter_") else 8
        for name in ("cadence-fold","record-peak"):
            successes=[]
            for worker in ("A","B"):
                item=dict(language=lang,family=family,n=n,w=w,c=c,method=name,worker=worker)
                gates=[]
                for arm in ("discovery","confirmation"):
                    ratios=[];resolved=True;fastest=Counter();times=[]
                    for (wr,ar,rep),points in sorted(observations.items()):
                        if (wr,ar)!=(worker,arm):continue
                        assert len(points)==16
                        best=min((m for m in points if m!=name),key=lambda m:(points[m][0],m))
                        fraction=points[name][0]/points[best][0];ratios.append(fraction);fastest[best]+=1;times.append(points[name][0])
                        for fn in (name,best):
                            t,calls,total=points[fn];resolved &= (t>=1000 or calls>=16 and total>=20000)
                        duels.append(dict(language=lang,family=family,n=n,w=w,c=c,method=name,worker=worker,arm=arm,rep=rep,fastest=best,candidate_fraction=f"{float(fraction):.7f}"))
                    if not ratios:
                        gates.append(False)
                        for field,val in [("groups",0),("required",required),("wins",0),("resolved",0),("median_fraction",""),("min_fraction",""),("max_fraction",""),("candidate_ns",""),("fastest","")]:
                            item[f"{arm}_{field}"]=val
                        continue
                    md=statistics.median(ratios);wins=sum(f<1 for f in ratios);complete=len(ratios)==required
                    gates.append(complete and resolved and wins==required and md<=Fraction(9,10))
                    for field,val in [("groups",len(ratios)),("required",required),("wins",wins),("resolved",int(resolved)),("median_fraction",f"{float(md):.6f}"),("min_fraction",f"{float(min(ratios)):.6f}"),("max_fraction",f"{float(max(ratios)):.6f}"),("candidate_ns",f"{float(statistics.median(times)):.2f}"),("fastest","|".join(f"{fn}={count}" for fn,count in sorted(fastest.items())))]:
                        item[f"{arm}_{field}"]=val
                item["worker_pass"]=int(all(gates));successes.append(all(gates));rows.append(item)
            for item in rows[-2:]:item["pass_both_workers"]=int(all(successes))
    for file,items in (("summary.csv",rows),("pairs.csv",duels)):
        with (a.root/file).open("w",newline="") as f:
            out=csv.DictWriter(f,fieldnames=items[0],lineterminator="\n");out.writeheader();out.writerows(items)
if __name__=="__main__":main()
