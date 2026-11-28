"""Per-fixture medians, all eligible control comparisons and predeclared release decision."""
from pathlib import Path
from collections import defaultdict,Counter
from statistics import median
import argparse,csv
root=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--raw',type=Path,default=root/'timings.csv')
parser.add_argument('--output',type=Path,default=root)
opts=parser.parse_args()
opts.output.mkdir(parents=True,exist_ok=True)
candidate='any-spacing-pair-sort'
specialists=['sorty-native-default','zermelo-native','radsort-native']
def read(name):
    with name.open() as f:return list(csv.DictReader(f))
def save(name,rows):
    with (opts.output/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def main():
    raw=read(opts.raw);assert len(raw)==2*2*13*9*17,len(raw)
    data=defaultdict(lambda:defaultdict(dict));route=defaultdict(set);order=defaultdict(set)
    for r in raw:
        k=r['panel'],int(r['n']),int(r['seed']);m=r['method'];rnd=int(r['round'])
        assert r['verified']=='true' and int(r['ns'])>0 and rnd not in data[k][m]
        data[k][m][rnd]=int(r['ns']);route[k,m].add(r['route']);order[k,rnd].add(int(r['order']))
    assert all(o==set(range(17)) for o in order.values())
    per_seed=[];summary=[];per_method=[]
    for (p,n,seed),ms in sorted(data.items()):
        assert len(ms)==17 and all(set(b)==set(range(9)) for b in ms.values())
        if not seed:continue
        times={m:median(b.values()) for m,b in ms.items()}
        non=[m for m in times if m!=candidate]
        best=min(non,key=lambda m:times[m]);spec=min(specialists,key=lambda m:times[m])
        per_seed.append(dict(panel=p,n=n,seed=seed,sha256=next(r['sha256'] for r in raw if r['panel']==p and int(r['n'])==n and int(r['seed'])==seed),
                candidate_ns=times[candidate],candidate_route='|'.join(route[(p,n,seed),candidate]),fastest=best,fastest_ns=times[best],
                control_over_candidate=times[best]/times[candidate],best_published=spec,published_over_candidate=times[spec]/times[candidate]))
        for m in non:
            per_method.append(dict(panel=p,n=n,seed=seed,method=m,control_ns=times[m],candidate_ns=times[candidate],
                                  ratio=times[m]/times[candidate],route='|'.join(route[(p,n,seed),m])))
    save('seed-results.csv',per_seed);save('method-by-seed.csv',per_method)
    for p in ('screen','confirmation'):
        for n in (4096,65536):
            subset=[r for r in per_seed if (r['panel'],r['n'])==(p,n)]
            ratios=[r['control_over_candidate']for r in subset];spec=[r['published_over_candidate']for r in subset]
            assert len(ratios)==12
            summary.append(dict(panel=p,n=n,seeds=len(ratios),fastest=Counter(r['fastest']for r in subset).most_common(),median_fastest_over_candidate=median(ratios),
                    median_candidate_over_fastest=median(1/r for r in ratios),min_ratio=min(ratios),max_ratio=max(ratios),candidate_wins=sum(x>1 for x in ratios),
                    median_best_published_over_candidate=median(spec),candidate_beats_best_published=sum(x>1 for x in spec),
                    passes=all(r['candidate_route'] in {'pairs','placed'} for r in subset) and min(ratios)>1 and median(1/r for r in ratios)<=0.9))
    save('decision.csv',summary)
    for r in summary:print(r)
    for m in ['mean-width-pair-sort','sorty-native-default','zermelo-native','radsort-native','bounded-presence-bitmap','counting-16','verified-progression']:
        data=[r for r in per_method if r['n']==4096 and r['method']==m]
        print(m,median(r['ratio'] for r in data),min(r['ratio'] for r in data),max(r['ratio'] for r in data),set(r['route'] for r in data))
if __name__=='__main__':main()
