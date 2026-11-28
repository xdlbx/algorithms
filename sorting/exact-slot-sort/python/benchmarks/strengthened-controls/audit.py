"""Regenerate per-seed elapsed-time fractions from checked complete-output trials."""
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
import argparse,csv
from statistics import median

D=Path(__file__).resolve().parent
POLICY=Fraction(9,10)
NAMES={'one-spill-sort':'dyadic-one-spill','twin-bucket-sort':'dyadic-pair-buckets',
       'mean-width-pair-sort':'mean-width-pair-sort','any-spacing-pair-sort':'spacing-pair-sort'}
NEW={'bitmap-64n','histogram-16n','verified-progression','gcd-bitmap'}
SIBLINGS={'same-loader-exact-slot','same-loader-one-spill','same-loader-twin-bucket','same-loader-any-spacing'}
def wr(path,rows):
    if rows:
        with path.open('w',newline='') as f:
            w=csv.DictWriter(f,rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
def fmt(x):return f'{float(x):.9f}'
def rng(x):return dict(min_fraction=fmt(min(x)),median_fraction=fmt(median(x)),max_fraction=fmt(max(x)),all_faster=int(max(x)<1),pass10=int(max(x)<1 and median(x)<=POLICY))
def run(archive,langs):
    qual=list(csv.DictReader(archive.open()))
    index={(r['family'],r['n'],r['rep']):r for r in csv.DictReader((D/'fixture-records.csv').open())}
    cells=[];duels=[];seeds=[];decisions=[]; outcomes={}
    for lang in langs:
        native=lang in ('python','ruby')
        methods=defaultdict(lambda:defaultdict(lambda:defaultdict(dict)))
        for r in csv.DictReader((D/'raw'/(lang+'.csv')).open()):
            key=(r['family'],r['n'],r['rep'])
            if r['method'].endswith(('ndarray-native','narray-native')):continue
            ref=index[key];seed=int(ref['seed']);it=int(ref['round'])
            mkey=(ref['panel'],ref['original_family'],int(r['n']))
            curr=methods[mkey][r['method']][seed]
            assert it not in curr and int(r['elapsed_ns'])>0 and r.get('verified','yes')=='yes'
            curr[it]=(int(r['elapsed_ns']),r['route'])
        target={(x['algorithm'],x['family'],int(x['n'])) for x in qual if x['language']==lang}
        for (panel,family,n),m in sorted(methods.items()):
            measured={i for cases in m.values() for i in cases}
            assert measured==set(range(1,6 if panel=='old5' else 10)),(lang,panel,family,n)
            assert all(set(inst)=={1,2,3} for cas in m.values() for inst in cas.values())
            assert all(set(cas)==measured for cas in m.values())
            for alg in sorted({a for a,f,size in target if (f,size)==(family,n)} | ({
                a for a,f,size in target} if family in ('duplicate_cadence','gapped_cadence','uniform64','range_outlier') else set())):
                k='public-native' if native else NAMES[alg]
                times={name:{s:median(x[0] for x in batch.values()) for s,batch in obs.items()} for name,obs in m.items()}
                competitors=sorted(set(m)-{k})
                selected=[t for t in competitors if t.removeprefix('same-loader-') in NEW]
                assert len(selected)==4
                established=[t for t in competitors if t not in selected and t not in SIBLINGS]
                def best(s,pool):return min(pool,key=lambda t:(times[t][s],t))
                new=[];old=[];full=[];frequent=Counter(); allroutes=set()
                prefix=dict(language=lang,algorithm=alg,entry='native-public' if native else 'source',
                            panel=panel,family=family,n=n,originally_qualifying=int((alg,family,n) in target))
                for s in sorted(measured):
                    winner=best(s,competitors);w2=best(s,selected);w3=best(s,established)
                    rates=[Fraction(times[k][s],times[w][s]) for w in (winner,w2,w3)]
                    full.append(rates[0]);new.append(rates[1]);old.append(rates[2]);frequent[winner]+=1
                    route='|'.join(sorted({v[1] for v in m[k][s].values()}));allroutes.add(route)
                    seeds.append(dict(**prefix,seed=s,candidate_median_ns=times[k][s],
                                      fastest=winner,fastest_median_ns=times[winner][s],candidate_fraction=fmt(rates[0]),
                                      fastest_new=w2,new_fraction=fmt(rates[1]),fastest_original=w3,original_fraction=fmt(rates[2]),route=route))
                active=allroutes<={'repaired','placed','pairs'}
                screen=int(active and max(full)<1 and median(full)<=POLICY)
                outcomes[lang,alg,panel,family,n]=screen
                fastest=min(competitors,key=lambda name:(median(times[name].values()),name))
                row=dict(**prefix,seeds=len(measured),rounds=3,fastest_by_median=fastest,
                         median_candidate_ns=median(times[k].values()),median_fastest_named_ns=median(times[fastest].values()),
                         per_seed_winners='|'.join(f'{w}:{c}' for w,c in frequent.most_common()),
                         **rng(full),median_fraction_vs_new=fmt(median(new)), median_fraction_vs_original=fmt(median(old)),
                         route='|'.join(sorted(allroutes)), screen=screen)
                cells.append(row)
                for name in competitors:
                    ratios=[Fraction(times[k][s],times[name][s]) for s in sorted(measured)]
                    duels.append(dict(**prefix,control=name,**rng(ratios)))
        for alg in sorted({a for a,f,n in target}):
            legal=sorted((f,n) for a,f,n in target if a==alg)
            both=[(f,n) for f,n in legal if all(outcomes[lang,alg,p,f,n] for p in ('challengeA','challengeB'))]
            allfour=[(f,n) for f,n in legal if all(outcomes[lang,alg,p,f,n] for p in ('old5','old9','challengeA','challengeB'))]
            decisions.append(dict(language=lang,algorithm=alg,prior_qualified_cells=len(legal),
                                  old5_pass=sum(outcomes[lang,alg,'old5',f,n] for f,n in legal),
                                  old9_pass=sum(outcomes[lang,alg,'old9',f,n] for f,n in legal),
                                  challengeA_pass=sum(outcomes[lang,alg,'challengeA',f,n] for f,n in legal),
                                  challengeB_pass=sum(outcomes[lang,alg,'challengeB',f,n] for f,n in legal),
                                  passes_both_fresh=len(both),passes_all_four=len(allfour),
                                  matching_both='|'.join(f'{f}/{n}' for f,n in both) or 'none',
                                  matching_all_four='|'.join(f'{f}/{n}' for f,n in allfour) or 'none',
                                  decision='retain' if allfour else 'mixed evidence; withhold' if both else 'withdraw'))
    prefix='' if len(langs)==5 else '-'.join(langs)+'-'
    for filename,rr in [('cells.csv',cells),('seeds.csv',seeds),('duels.csv',duels),('decisions.csv',decisions)]:
        wr(D/(prefix+filename),rr)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--qual',type=Path,default=D/'historical-qualifying-cells.csv')
    ap.add_argument('languages',nargs='*',default=['java','cpp','rust','python','ruby'])
    arg=ap.parse_args();run(arg.qual,arg.languages)
