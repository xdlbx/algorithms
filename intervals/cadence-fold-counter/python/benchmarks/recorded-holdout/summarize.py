"""Validate a retained panel against the manifest, then summarize the paired observations."""
import argparse
from collections import Counter,defaultdict
import csv
from fractions import Fraction
from pathlib import Path
from statistics import median
from run import HERE, RUBY, FIXTURES, METHODS, schedule

def write(path,headers,rows):
    with path.open('w',newline='') as out:
        wr=csv.writer(out,lineterminator='\n')
        wr.writerow(headers.split())
        wr.writerows(rows)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--python-results',type=Path,default=HERE/'results')
    p.add_argument('--ruby-results',type=Path,default=RUBY/'results')
    p.add_argument('--fixtures',type=Path,default=FIXTURES)
    p.add_argument('--output',type=Path,default=HERE)
    a=p.parse_args()
    pairs=[];groups=defaultdict(list);gates=defaultdict(list)
    for path in sorted([*a.python_results.glob('*.csv'),*a.ruby_results.glob('*.csv')]):
        mode,worker,stage=path.stem.split('-')
        primary=mode in ('cpython','cruby')
        records=schedule(a.fixtures,stage,worker,not primary)
        with path.open() as inp: raw=list(csv.DictReader(inp))
        if len(raw)!=len(records)*len(METHODS):
            raise ValueError(f'incomplete worker: {path}')
        for i,r in enumerate(records):
            panel={}
            for order,name in enumerate(r['methods'].split('|')):
                z=raw[i*len(METHODS)+order]
                if ([z[k] for k in ('source','stage','id','n','w','c')]!=[r[k] for k in ('source','stage','id','n','w','c')]
                        or z['method']!=name or int(z['order'])!=order or z['result']!=r['expected']
                        or (z['mode'],z['worker'])!=(mode,worker)):
                    raise ValueError((path,i,name))
                ns,calls=map(int,(z['elapsed_ns'],z['calls']))
                if ns<=0 or not 1<=calls<=4096: raise ValueError((ns,calls))
                panel[name]=(Fraction(ns,calls),ns,calls)
            for candidate in ('excursion-fold','run-fold'):
                best=min((m for m in panel if m!=candidate),key=lambda m:(panel[m][0],m))
                x,y=panel[candidate],panel[best]
                ratio=x[0]/y[0]
                resolved=all(t[0]>=1000 or (t[2]>=16 and t[1]>=20000) for t in (x,y))
                status='short-diagnostic' if r['source']=='meter' and r['n']!='256' else 'complete'
                key=(candidate,mode,worker,r['source'],int(r['w']),int(r['c']),stage,status)
                groups[key].append((ratio,best,x[0],y[0],resolved))
                pairs.append([*key,r['id'],r['n'],r['expected'],best,ratio.numerator,ratio.denominator,
                              float(ratio),float(x[0]),float(y[0]),int(resolved)])
    summary=[]
    for key,vs in sorted(groups.items()):
        candidate,mode,worker,source,w,c,stage,status=key
        ratios,methods,x,y,resolved=zip(*vs)
        wins=sum(r<1 for r in ratios)
        med=median(ratios)
        expected=6 if source=='meter' else 8
        passed=(status=='complete' and len(vs)==expected and wins==len(vs) and med<=Fraction(9,10) and all(resolved))
        summary.append([*key,len(vs),wins,float(med),float(median(x)),float(median(y)),sum(resolved),
                        int(passed),'|'.join(f'{m}={n}' for m,n in sorted(Counter(methods).items()))])
        if status=='complete':
            gates[(candidate,mode,source,w,c)].append((worker,stage,passed))
    decision=[]
    for k,vs in sorted(gates.items()):
        primary=k[1] in ('cpython','cruby')
        all_four={(w,s) for w,s,_ in vs}=={(w,s) for w in ('A','B') for s in ('discovery','confirmation')}
        decision.append([*k,'two-worker primary' if primary else 'one-worker supplement',sum(p for w,s,p in vs),len(vs),
                         int(primary and all_four and all(p for w,s,p in vs))])
    a.output.mkdir(parents=True,exist_ok=True)
    shared='candidate mode worker source w c stage availability'
    write(a.output/'pairs.csv',shared+' id n expected fastest numerator denominator fraction candidate_ns fastest_ns resolved',pairs)
    write(a.output/'summary.csv',shared+' groups wins fraction candidate_ns fastest_ns resolved passes fastest',summary)
    write(a.output/'decision.csv','candidate mode source w c scope passing_arms measured_arms pass',decision)
if __name__=='__main__': main()
