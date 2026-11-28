"""Prospective per-seed strongest-rival gate and summary charts for the held-out panel."""
from pathlib import Path
from statistics import median
import csv
from collections import defaultdict,Counter
import sys

def read(p):
    with p.open() as f:return list(csv.DictReader(f))
def write(p,rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def main():
    root=Path(__file__).resolve().parent;schedroot=Path(sys.argv[1]) if len(sys.argv)>1 else root/'schedules'
    allseeds=[];cells=[]
    for language,method in [('swift','mean-width-pair-sort'),('javascript','number-lane-mean-width')]:
        plan={(r['family'],int(r['n']),int(r['rep'])):r['methods'].split('|') for r in read(schedroot/(language+'-schedule.csv'))}
        groups=defaultdict(dict)
        for row in read(root/('heldout-'+language+'.csv')):
            k=(row['family'],int(row['n']),int(row['rep']));name=row['method']
            assert name not in groups[k] and plan[k][int(row['order'])]==name
            assert int(row['elapsed_ns'])>0 and row['language'].lower()==language
            groups[k][name]=int(row['elapsed_ns']),row['route']
        assert set(groups)==set(plan) and all(set(q)==set(plan[k]) for k,q in groups.items())
        percell=defaultdict(list)
        for (family,n,rep),times in sorted(groups.items()):
            if not rep:continue
            best=min((m for m in times if m!=method),key=lambda m:(times[m][0],m))
            elapsed,route=times[method];ratio=times[best][0]/elapsed
            record=dict(language=language,family=family,n=n,rep=rep,candidate=method,route=route,
                   fastest_control=best,candidate_ns=elapsed,best_ns=times[best][0],ratio=round(ratio,7))
            percell[family,n].append(record);allseeds.append(record)
        for (family,n),group in percell.items():
            assert len(group)==9
            rr=[r['ratio'] for r in group]; winners=Counter(r['fastest_control'] for r in group)
            placed=all(r['route'] in {'placed','pairs'} for r in group)
            passed=placed and min(x['candidate_ns'] for x in group)>=1000 and min(rr)>1 and median(rr)>=1.05
            cells.append(dict(language=language,family=family,n=n,successful_placements=sum(x['route'] in {'placed','pairs'} for x in group),
                 faster_repeats=sum(x>1 for x in rr),min_ratio=min(rr),median_ratio=median(rr),max_ratio=max(rr),
                 fastest_controls='|'.join(f'{m}={v}' for m,v in sorted(winners.items())),cell_pass=passed,
                 real_timestamp_qualifier=bool(passed and family=='trace_seconds')))
    write(root/'heldout-seeds.csv',allseeds);write(root/'heldout-summary.csv',cells)
    for c in cells:
        if c['family']=='trace_seconds' or c['cell_pass']: print(c)
if __name__=='__main__':main()
