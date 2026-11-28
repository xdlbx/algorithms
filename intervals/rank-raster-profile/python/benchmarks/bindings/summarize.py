"""Cross-check each retained output, method order and scope, then compute matched ratios."""
import argparse
from collections import Counter,defaultdict
import csv
from fractions import Fraction
from pathlib import Path
from statistics import median
from run import HERE,RUBY,FIX,plan

def write(p,fields,rows):
    with p.open('w',newline='') as f:
        out=csv.writer(f,lineterminator='\n');out.writerow(fields.split());out.writerows(rows)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--python-results',type=Path,default=HERE/'results')
    p.add_argument('--ruby-results',type=Path,default=RUBY/'results')
    p.add_argument('--fixtures',type=Path,default=FIX)
    p.add_argument('--output',type=Path,default=HERE)
    a=p.parse_args();pairs=[];groups=defaultdict(list);verdicts=defaultdict(list)
    for path in sorted([*a.python_results.glob('*.csv'),*a.ruby_results.glob('*.csv')]):
        mode,worker,stage=path.stem.split('-')
        sets=defaultdict(lambda:defaultdict(list))
        with path.open() as f:
            reader=iter(csv.DictReader(f))
            for r in plan(a.fixtures,mode,worker,stage):
                for order,name in enumerate(r['methods'].split('|')):
                    z=next(reader,None)
                    if not z or [z[k] for k in ('source','stage','id','n','w','representation','batch','sha256')]!=[
                            r[k] for k in ('source','stage','id','n','w','representation','batch','sha256')]:
                        raise ValueError((path,r['id'],order,'missing/mismatched row'))
                    if (z['mode'],z['worker'],z['method'],z['profile'],int(z['order']))!=(mode,worker,name,r['expected'],order):
                        raise ValueError((path,r['id'],name,'wrong profile or method order'))
                    ns,calls=int(z['elapsed_ns']),int(z['calls'])
                    if ns<1 or not 1<=calls<=128:raise ValueError((name,ns,calls))
                    key=(r['representation'],r['source'],int(r['w']),r['stage'],r['id'])
                    sets[key][name].append((Fraction(ns,calls),ns,calls))
            if next(reader,None) is not None:raise ValueError('unexpected extra rows '+str(path))
        for (rep,source,w,stage,ident),panel in sorted(sets.items()):
            if any(len(values)!=3 for values in panel.values()):raise ValueError('missing batch')
            med={m:sorted(batch)[1] for m,batch in panel.items()}
            for cand in ('pure-rank','native-rank'):
                if cand not in panel:continue
                best=min((m for m in panel if m!=cand),key=lambda m:(med[m][0],m))
                x,y=med[cand],med[best]
                resolved=all(z[0]>=1000 or (z[2]>=16 and z[1]>=20000) for z in (x,y))
                ratio=x[0]/y[0]
                group=cand,mode,rep,source,w,worker,stage
                pairs.append([*group,ident,best,ratio.numerator,ratio.denominator,float(ratio),
                              float(x[0]),float(y[0]),int(resolved),len(med)-1])
                groups[group].append((ratio,best,x[0],y[0],resolved))
    arms=[]
    for key,vs in sorted(groups.items()):
        ratios,names,x,y,r=zip(*vs)
        m=median(ratios);wins=sum(q<1 for q in ratios)
        passed=len(vs)==8 and wins==8 and m<=Fraction(9,10) and all(r)
        arms.append([*key,len(vs),wins,float(m),float(median(x)),float(median(y)),sum(r),int(passed),
                 '|'.join(f'{n}={count}' for n,count in sorted(Counter(names).items()))])
        verdicts[key[:-2]].append((key[-2],key[-1],passed))
    gate=[]
    for k,vs in sorted(verdicts.items()):
        primary=k[1] in ('cpython','cruby')
        both={(w,s) for w,s,_ in vs}=={(w,s) for w in ('A','B') for s in ('discovery','confirmation')}
        gate.append([*k,'two-worker primary' if primary else 'one-date/stage supplement',
                     sum(v for w,s,v in vs),len(vs),int(primary and both and all(v for w,s,v in vs))])
    a.output.mkdir(exist_ok=True,parents=True)
    cols='candidate mode representation source w worker stage'
    write(a.output/'pairs.csv',cols+' id fastest numerator denominator fraction candidate_ns fastest_ns resolved competitors',pairs)
    write(a.output/'summary.csv',cols+' groups wins fraction candidate_ns fastest_ns resolved passes fastest',arms)
    write(a.output/'decision.csv','candidate mode representation source w scope arms_passing arms_measured pass',gate)
if __name__=='__main__': main()
