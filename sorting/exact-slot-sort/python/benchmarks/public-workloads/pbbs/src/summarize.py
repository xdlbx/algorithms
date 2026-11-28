"""Summarize paired full-result checks, keeping single-pass correctness separate."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from pathlib import Path
import re
from statistics import median

D=Path(__file__).resolve().parents[1];OUT=D/'results'
LANGUAGES=('cpp','java','rust','go','python','ruby','swift','javascript')
CANDIDATES={'exact-slot-sort','one-spill-sort','twin-bucket-sort','any-spacing-pair-sort','mean-width-pair-sort','mean-width-native-binding','mean-width-bigint-reference'}
def read(path):
    with path.open(newline='') as f:return list(csv.DictReader(f))
def write(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
def fmt(x):return f'{x:.5f}'
def main():
    summary=[];checks=[];driver=[]
    for lang in LANGUAGES:
        cells=defaultdict(lambda:defaultdict(dict))
        for r in read(OUT/(lang+'.csv')):
            assert r['language']==lang and r['verified']=='yes' and int(r['elapsed_ns'])>0
            key=(r['family'],int(r['n']));m=r['method'];rep=int(r['rep'])
            assert rep not in cells[key][m]
            cells[key][m][rep]=(int(r['elapsed_ns']),r['route'])
        assert len(cells)==4
        for (family,n),methods in cells.items():
            measured=n==10**6 or lang=='cpp';reps=list(range(1,6)) if measured else []
            assert all(set(samples)=={0,*reps} for samples in methods.values())
            candidates=sorted(CANDIDATES & methods.keys());assert len(candidates)=={'javascript':2,'swift':1,'python':6,'ruby':6}.get(lang,5)
            controls=sorted(methods.keys()-CANDIDATES)
            for name in candidates:
                obj=methods[name]
                variant={'mean-width-native-binding':'native-binding','mean-width-bigint-reference':'bigint-reference'}.get(name,'public-source')
                algo='mean-width-pair-sort' if variant!='public-source' else name
                routes='|'.join(f'{k}={v}' for k,v in sorted(Counter(z[1] for z in obj.values()).items()))
                checks.append(dict(algorithm=algo,implementation=variant,language=lang,family=family,n=n,verified_calls=len(obj),
                                   routes=routes,comparison='element-for-element with isortCheck-verified reference'))
                if not measured:continue
                costs=[obj[r][0] for r in reps]
                winner=min(controls,key=lambda k:median(methods[k][r][0] for r in reps))
                best=[min(methods[m][r][0] for m in controls) for r in reps]
                ratios=[a/b for a,b in zip(best,costs)]
                all_ratios=[min(t[r][0] for k,t in methods.items() if k!=name)/obj[r][0] for r in reps]
                pbbs=[methods['pbbs-parallel-w1-u64-copyback'][r][0]/obj[r][0] for r in reps] if lang=='cpp' else []
                summary.append(dict(algorithm=algo,implementation=variant,language=lang,family=family,n=n,measured_pairs=len(reps),
                    candidate_median_ms=fmt(median(costs)/1e6),fastest_external_by_median=winner,
                    external_median_ms=fmt(median(methods[winner][r][0] for r in reps)/1e6),
                    median_fastest_external_over_candidate=fmt(median(ratios)),min_fastest_external_over_candidate=fmt(min(ratios)),
                    max_fastest_external_over_candidate=fmt(max(ratios)),wins_against_every_external=sum(x>1 for x in ratios),
                    median_fastest_other_method_over_candidate=fmt(median(all_ratios)),wins_against_every_other_method=sum(x>1 for x in all_ratios),
                    median_pbbs_parallel_w1_over_candidate=fmt(median(pbbs)) if pbbs else '',route_counts='|'.join(f'{k}={v}' for k,v in sorted(Counter(obj[i][1] for i in reps).items()))))
    summary.sort(key=lambda r:(r['algorithm'],r['language'],r['implementation'],r['n'],r['family']))
    checks.sort(key=lambda r:(r['algorithm'],r['language'],r['implementation'],r['n'],r['family']))
    write(OUT/'candidate-summary.csv',summary);write(OUT/'checks.csv',checks)
    for r in read(OUT/'fixtures.csv'):
        for method,workers in [('serialRadixSort',1),('parallelRadixSort',1),('parallelRadixSort',4)]:
            n=int(r['n']);family=r['generator'];log=(OUT/f'{family}-{n}-{method}-w{workers}.log').read_text()
            bits=int(re.search(r'bits = (\d+)',log)[1]);assert bits==(n-1).bit_length()
            ts=re.findall(r'Parlay time:\s*([.\d]+)',log);assert len(ts)==3
            driver.append(dict(family=family,n=n,bits=bits,method=method,workers=workers,
                round1_seconds=ts[0],round2_seconds=ts[1],round3_seconds=ts[2],output_checked='yes'))
    write(OUT/'official-driver.csv',driver)
    print(f'{len(summary)} paired timing cells; {sum(r["verified_calls"] for r in checks)} verified candidate calls; {len(driver)} original PBBS checker runs')
if __name__=='__main__':main()
