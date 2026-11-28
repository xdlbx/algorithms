"""Validate paired per-fixture timings and emit comparisons to the fastest eligible median."""
from statistics import median
from pathlib import Path
from collections import defaultdict, Counter
import csv
import argparse

HERE = Path(__file__).resolve().parent
candidate = 'mean-width-pair-sort'
def load(path):
    with path.open() as f: return list(csv.DictReader(f))
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--lanes',action='store_true',help='summarize the follow-up JavaScript representation screen')
    args=parser.parse_args()
    candidate = 'number-lane-mean-width' if args.lanes else 'mean-width-pair-sort'
    prefix = 'lane-' if args.lanes else ''
    plan = {(r['family'],r['n'],r['rep']):r['methods'].split('|') for r in load(HERE/(prefix+'schedule.csv'))}
    output=[]
    for tag,language in ([('javascript-lane','JavaScript')] if args.lanes else [('swift','Swift'),('javascript','JavaScript')]):
        table=defaultdict(lambda:defaultdict(dict)); seen=set()
        raw=load(HERE/(tag+'-timings.csv'))
        for row in raw:
            f,n,rep,m=[row[k] for k in ('family','n','rep','method')]
            ix=f,n,rep,m
            assert ix not in seen and row['language']==language
            seen.add(ix)
            assert plan[f,n,rep][int(row['order'])]==m and int(row['elapsed_ns'])>0
            if int(rep): table[f,n][m][int(rep)]=(int(row['elapsed_ns']),row['route'])
        assert seen == {(f,n,r,m) for (f,n,r),methods in plan.items() for m in methods}
        for (family,n),ms in sorted(table.items()):
            assert all(set(q)=={1,2,3,4,5} for q in ms.values())
            time={m:median(x[0] for x in q.values()) for m,q in ms.items()}
            best=min((m for m in ms if m!=candidate),key=lambda m:(time[m],m))
            paired=[ms[best][i][0]/ms[candidate][i][0] for i in range(1,6)]
            native=[ms['native'][i][0]/ms[candidate][i][0] for i in range(1,6)]
            routes=Counter(x[1] for x in ms[candidate].values())
            output.append(dict(language=language,family=family,n=n,best_control=best,
                candidate_median_ns=time[candidate],control_median_ns=time[best],
                best_over_candidate=round(median(paired),5),paired_min=round(min(paired),5),paired_max=round(max(paired),5),
                candidate_wins_reps=sum(x>1 for x in paired),native_over_candidate=round(median(native),5),
                routes='|'.join(f'{r}={routes[r]}' for r in sorted(routes))))
    with (HERE/(prefix+'summary.csv')).open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=output[0]);writer.writeheader();writer.writerows(output)
    for language in dict.fromkeys(r['language'] for r in output):
        rows=[r for r in output if r['language']==language]
        print(language,'cells',len(rows),'favoring by median',sum(r['best_over_candidate']>1 for r in rows),
              'all five faster above 10%:',[(r['family'],r['n'],r['best_over_candidate']) for r in rows if r['paired_min']>1.1])
        print('controls',Counter(r['best_control'] for r in rows),'best cell',max(rows,key=lambda r:r['best_over_candidate']))
if __name__=='__main__':main()
