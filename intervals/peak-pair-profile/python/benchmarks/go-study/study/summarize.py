import argparse,csv
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import median
def main():
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args()
    data=defaultdict(dict);raw=0;calls=0
    for worker in 'AB':
      for stage in ('discovery','confirmation'):
        with (a.out/f'{worker}-{stage}.csv').open() as f:
          for r in csv.DictReader(f):
            assert r['worker']==worker and r['stage']==stage and r['verified']=='yes'
            c=int(r['calls']);t=int(r['elapsed_ns']);assert c>=5 and t>=5_000_000
            key=(r['source'],int(r['w']),worker,stage,r['id']);assert r['method'] not in data[key]
            data[key][r['method']]=Fraction(t,c);raw+=1;calls+=c
    roll=[];pair=[]
    for source,w in sorted({k[:2] for k in data}):
      for method in ('rank-sectors','rank-global','aligned-prune'):
        gates=[];cell=[]
        for worker in 'AB':
          for stage in ('discovery','confirmation'):
            group=[(key,v) for key,v in data.items() if key[:4]==(source,w,worker,stage)];assert len(group)==8
            ratios=[];wins=0;leaders=Counter();at=[];bt=[]
            for key,v in group:
                best=min((m for m in v if m!=method),key=v.get);r=v[method]/v[best]
                wins+=r<1;ratios.append(r);at.append(v[method]);bt.append(v[best]);leaders[best]+=1
                pair.append((source,w,method,worker,stage,key[-1],best,float(r)))
            md=median(ratios);gates.append(wins==8 and md<=Fraction(9,10))
            cell.append((source,w,method,worker,stage,len(group),wins,float(md),float(median(at)),float(median(bt)),'|'.join(f'{k}:{v}' for k,v in sorted(leaders.items()))))
        roll.extend([(*r,int(all(gates))) for r in cell])
    for fname,header,rows in [('summary.csv','source,w,candidate,worker,stage,groups,wins,median_candidate_over_fastest,candidate_ns,fastest_ns,leaders,pass_both_workers',roll),('paired.csv','source,w,candidate,worker,stage,id,fastest,candidate_over_fastest',pair)]:
      with (a.out/fname).open('w',newline='') as f:
        out=csv.writer(f,lineterminator='\n');out.writerow(['language',*header.split(',')]);out.writerows(('go',*row) for row in rows)
    print(raw,'observations',calls,'verified timed calls; qualified',sorted({r[:3] for r in roll if r[-1]}))
    for method in ('rank-sectors','rank-global','aligned-prune'):
        by=defaultdict(list)
        for r in roll:
            if r[2]==method:by[r[:2]].append(r[7])
        print(method,{k:round(max(v),4) for k,v in by.items()})
if __name__=='__main__':main()
