import argparse,csv,itertools,statistics
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
def main(folder):
    grouped=defaultdict(dict)
    for p in sorted(folder.glob('*-*.csv')):
        if p.stem.split('-')[-1] not in {'discovery','confirmation'}:continue
        lang,arm=p.stem.split('-')
        for r in csv.DictReader(p.open()):
            if int(r['rep'])==0:continue
            fam,n,w,c,rep=r['family'],int(r['n']),int(r['w']),int(r['c']),int(r['rep'])
            panel=grouped[(lang,fam,n,w,c)][arm,rep]=grouped[(lang,fam,n,w,c)].get((arm,rep),{})
            assert r['method'] not in panel
            panel[r['method']]=(Fraction(int(r['elapsed_ns']),int(r['calls'])),int(r['calls']),int(r['elapsed_ns']))
    out=[]
    for (lang,fam,n,w,c),rows in grouped.items():
        for method,scope in itertools.product(['cadence-fold','record-peak'],['all','external-controls']):
            row=dict(language=lang,family=fam,n=n,w=w,c=c,method=method,comparison=scope)
            stages=[]
            for arm in ('discovery','confirmation'):
                cases=[v for k,v in rows.items() if k[0]==arm]
                assert len(cases)>=6
                fractions=[]; winners=[];resolved=True;t=[]
                for v in cases:
                    assert len(v) in (16,18)
                    controls=set(v)-{method}
                    if scope=='external-controls':controls-={'cadence-fold','record-peak'}
                    best=min(controls,key=lambda s:(v[s][0],s))
                    for s in (best,method):
                        ns,calls,total=v[s];resolved &= ns>=1000 or (calls>=16 and total>=20000)
                    fractions.append(v[method][0]/v[best][0]);winners.append(best);t.append(v[method][0])
                median=statistics.median(fractions);wins=sum(f<1 for f in fractions)
                row.update({f'{arm}_fraction':f'{float(median):.6f}',f'{arm}_min_fraction':f'{float(min(fractions)):.6f}',f'{arm}_max_fraction':f'{float(max(fractions)):.6f}',f'{arm}_wins':wins,f'{arm}_total':len(cases),f'{arm}_resolved':int(resolved),f'{arm}_candidate_ns':f'{float(statistics.median(t)):.2f}',f'{arm}_fastest':'|'.join(f'{s}={winners.count(s)}' for s in sorted(set(winners)))})
                stages.append(wins==len(cases) and resolved and median<=Fraction(9,10))
            row['pass_both']=int(all(stages));out.append(row)
    if out:
        with (folder/'summary.csv').open('w',newline='') as f:
            wr=csv.DictWriter(f,fieldnames=out[0],lineterminator='\n');wr.writeheader();wr.writerows(out)
        for r in out:
            if r['pass_both'] and r['comparison']=='all': print(r['language'],r['family'],r['n'],r['method'],r['discovery_fraction'],r['confirmation_fraction'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);main(p.parse_args().folder)
