"""Recompute language-scoped sorting evidence from the git checkout's archived raw trials."""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import zipfile
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import median

SLUG = {"dyadic-strict":"exact-slot-sort", "dyadic-one-spill":"one-spill-sort",
        "dyadic-pair-buckets":"twin-bucket-sort", "spacing-pair-sort":"any-spacing-pair-sort",
        "mean-width-pair-sort":"mean-width-pair-sort"}
FAMILY_SET=set(SLUG.values())
OUTPUT = Path(__file__).resolve().parent


def csvrows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("w", newline="") as f:
        writer=csv.DictWriter(f,rows[0].keys(),lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k:(format(float(v), ".10g") if isinstance(v,(float,Fraction)) else v) for k,v in row.items()})


def main(repo,out,fresh):
    base=repo/"sorting/exact-slot-sort"; mw=repo/"sorting/mean-width-pair-sort"
    summaries=[];direct=[];sources=[];staged=[]
    def register(name,path,rows,candidates,sibling_methods,diagnostics=(),language=None,profile=None,tag="shipping",member=None):
        if profile: rows=[r for r in rows if r["profile"]==profile]
        origin = ("$AUDIT/"+path.relative_to(fresh).as_posix() if path.is_relative_to(fresh)
                  else path.relative_to(repo).as_posix())
        ref=origin+("!"+member if member else "")
        sha=hashlib.sha256(path.read_bytes()).hexdigest()
        sources.append(dict(panel=name,source=ref,sha256_of_repository_file=sha,rows=len(rows)))
        group=defaultdict(lambda:defaultdict(dict))
        for r in rows:
            rep=int(r["rep"])
            if rep==0:continue
            assert r.get("verified","yes")=="yes" and r.get("valid","yes")=="yes",r
            lang=r.get("language",language)
            assert lang
            key=(lang,r["family"],int(r["n"]))
            method=r['method']
            if 'ndarray-native' in method or 'narray-native' in method:continue
            if r.get("contract","object")!="object":continue
            assert rep not in group[key][method]
            time=int(r['elapsed_ns']); assert time>0
            group[key][method][rep]=(time,r['route'])
        for (lang,family,n),methods in sorted(group.items()):
            for candidate,slug in candidates.items():
                if candidate not in methods:continue
                obs=methods[candidate]; ids=sorted(obs); assert ids==list(range(1,len(ids)+1))
                time=lambda method,i:methods[method][i][0]
                medtime=lambda method:median(time(method,i) for i in ids)
                assert all(set(v)==set(ids) for v in methods.values())
                controls=[m for m in methods if m not in sibling_methods and m not in diagnostics and m!=candidate]
                if not controls:continue
                allshipped=[m for m in methods if m!=candidate and m not in diagnostics]
                external=[m for m in controls]
                ratios=lambda m:[time(m,i)/time(candidate,i) for i in ids]
                for method in sorted(methods.keys()-{candidate}):
                    vals=ratios(method)
                    direct.append(dict(algorithm=slug,entry=candidate,panel=name,source=ref,language=lang,family=family,n=n,
                       comparator=method,comparator_class="nonshipping-experiment" if method in diagnostics else "candidate-or-sibling" if method in sibling_methods else "control",
                       pairs=len(ids),wins=sum(v>1 for v in vals),paired_min=min(vals),paired_median=median(vals),paired_max=max(vals),
                       candidate_median_ns_per_key=medtime(candidate)/n,baseline_median_ns_per_key=medtime(method)/n))
                for mode,available in (("controls",external),("controls-and-shipped-siblings",allshipped)):
                    best=min(available,key=lambda m:(medtime(m),m))
                    vals=ratios(best)
                    # Exact per-seed candidate time divided by the fastest eligible control.
                    shares=[Fraction(time(candidate,i),min(time(m,i) for m in available)) for i in ids]
                    med_share=median(shares)
                    floors=[1/share for share in shares]
                    row=dict(algorithm=slug,entry=candidate,implementation=tag,panel=name,source=ref,language=lang,family=family,n=n,control_scope=mode,
                        control_methods="|".join(sorted(available)),best_control=best,pairs=len(ids),
                        candidate_median_ns_per_key=medtime(candidate)/n,control_median_ns_per_key=medtime(best)/n,
                        paired_min=min(vals),paired_median=median(vals),paired_max=max(vals),
                        wins_vs_median_selected=sum(v>1 for v in vals),floor_vs_every_trial_control=min(floors),
                        median_vs_every_trial_control=median(floors),wins_vs_every_trial_control=sum(v>1 for v in floors),
                        median_candidate_fraction_vs_each_seed_fastest=med_share,
                        median_candidate_fraction_exact=str(med_share),
                        max_candidate_fraction_vs_each_seed_fastest=max(shares),
                        median_elapsed_time_reduction=1-med_share,
                        route_counts="|".join(f"{r}={sum(v[1]==r for v in obs.values())}" for r in sorted({v[1] for v in obs.values()})),
                        shortest_candidate_or_selected_ns=min([time(candidate,i) for i in ids]+[time(best,i) for i in ids]))
                    summaries.append(row)

    for p in sorted(base.glob('*/benchmarks/timings.csv')):
        register('primary',p,csvrows(p),SLUG,set(SLUG))
    for label,directory in [('million-held-out',base/'python/benchmarks/large-inputs/raw'),
                            ('missing-cells-held-out',mw/'python/benchmarks/missing-cells/raw')]:
        for p in sorted(directory.glob('*.csv')):
            register(label,p,csvrows(p),SLUG,set(SLUG))
    for lang in ['python','ruby']:
        p=mw/f'python/benchmarks/native-binding/package-{lang}.csv'
        # ffi-std-sort is a same-contract standard sort; diagnostic ffi-mean-width is the same algorithm.
        register('packaged-native',p,csvrows(p),{'public-native':'mean-width-pair-sort'},
                 {'pure-port','public-native'},{'ffi-mean-width'},tag='optional-public-native')
    p=mw/'cpp/compiler-study/timings.csv'
    col={'mean-divide':'mean-width-pair-sort','exact-slot':'exact-slot-sort','any-spacing':'any-spacing-pair-sort'}
    register('compiler-native-O3',p,csvrows(p),col,set(col),{'mean-certified','mean-lower'},language='cpp',profile='O3-native')
    p=mw/'cpp/compiler-study/libdivide-timings.csv'
    register('compiler-libdivide-O3',p,csvrows(p),{'mean-divide':'mean-width-pair-sort'},{'mean-divide'},
             {'mean-certified','mean-lower'},language='cpp',profile='O3-native',tag='mechanism-only')
    archive=repo/'sorting/one-spill-sort/cpp/research/original-study/Dyadic-sort-research-artifact.zip'
    original={'grid':'exact-slot-sort','grid_one_spill':'one-spill-sort'}
    with zipfile.ZipFile(archive) as z:
        for label,member in [('original-evaluation','dyadic-sort/bench/evaluation-timings.csv'),
                             ('original-trace','dyadic-sort/trace/evaluation-timings.csv'),
                             ('original-Balanced-Learned-Sort','dyadic-sort/bench/supplement/portable-timings.csv')]:
            rows=list(csv.DictReader(io.StringIO(z.read(member).decode())))
            register(label,archive,rows,original,set(original),language='cpp',tag='original-predecessor',member=member)
    assert {p.stem for p in (fresh/'raw').glob('*.csv')} == {'cpp','java','rust','python','ruby'}
    assert {p.stem for p in (fresh/'native-raw').glob('*.csv')} == {'python','ruby'}
    for p in sorted((fresh/'raw').glob('*.csv')):
        register('fresh-nine',p,csvrows(p),SLUG,set(SLUG))
    for p in sorted((fresh/'native-raw').glob('*.csv')):
        register('fresh-nine-native',p,csvrows(p),{'public-native':'mean-width-pair-sort'},
                 set(SLUG)|{'public-native'},tag='optional-public-native')
    roll=[]
    cohort=defaultdict(list)
    for r in summaries:cohort[r['algorithm'],r['language'],r['implementation'],r['panel'],r['control_scope']].append(r)
    for (alg,lang,entry,panel,mode),records in sorted(cohort.items()):
        wins=[r for r in records if r['wins_vs_every_trial_control']==r['pairs']]
        key=lambda r: r['floor_vs_every_trial_control']
        best=max(wins or records,key=key)
        roll.append(dict(algorithm=alg,language=lang,implementation=entry,panel=panel,control_scope=mode,
               cells=len(records),paired_median_wins=sum(r['paired_median']>1 for r in records),
               all_reps_vs_best=sum(r['wins_vs_median_selected']==r['pairs'] for r in records),
               all_reps_vs_every_control=len(wins),example_family=best['family'],example_n=best['n'],example_reps=best['pairs'],
               example_best_control=best['best_control'],example_paired_min=best['paired_min'],example_paired_median=best['paired_median'],
               example_paired_max=best['paired_max'],example_floor=best['floor_vs_every_trial_control']))
    out.mkdir(parents=True,exist_ok=True)
    write(out/'paired-cells.csv',summaries);write(out/'named-controls.csv',direct);write(out/'languages.csv',roll)
    write(out/'sources.csv',sources)
    policies=[]
    for slug in sorted(FAMILY_SET):
      for lang in ['cpp','java','rust','python','ruby']:
       for mode in ['controls','controls-and-shipped-siblings']:
        rows=[r for r in summaries if (r['algorithm'],r['language'],r['control_scope'])==(slug,lang,mode) and r['implementation']=='shipping']
        good=[r for r in rows if r['pairs']>=5 and r['wins_vs_every_trial_control']==r['pairs']]
        three=[r for r in rows if r['pairs']==3 and r['wins_vs_every_trial_control']==3]
        native=[r for r in summaries if (r['algorithm'],r['language'],r['control_scope'],r['implementation'])==(slug,lang,mode,'optional-public-native')
                and r['wins_vs_every_trial_control']==r['pairs']]
        best=max(good or native or three or rows,key=lambda r:r['floor_vs_every_trial_control'])
        policies.append(dict(algorithm=slug,language=lang,scope=mode,measured_cells=len(rows),five_plus_sweep_cells=len(good),
            three_pair_sweep_cells=len(three),native_five_pair_sweep_cells=len(native),
            status='observed robust method advantage' if good else 'public native entry only' if native else 'three-pair support only' if three else 'no robust advantage in measured panels',
            panel=best['panel'],family=best['family'],n=best['n'],entry=best['entry'],repetitions=best['pairs'],
            example_floor=best['floor_vs_every_trial_control'],example_paired_median=best['paired_median'],
            example_paired_min=best['paired_min'],example_paired_max=best['paired_max'],control=best['best_control']))
    write(out/'entrypoint-evidence.csv',policies)
    admission(out, summaries)
    print(len(summaries),'cell/scope rows;',len(direct),'named pairs;',len(roll),'language-panel rollups; source files',len(sources))


def admission(out, rows):
    candidates = [(a,lang,"pure/source","primary","fresh-nine") for a in sorted(FAMILY_SET)
                  for lang in ("cpp","java","rust","python","ruby")]
    candidates += [("mean-width-pair-sort",lang,"optional native public ABI","packaged-native","fresh-nine-native")
                   for lang in ("python","ruby")]
    # Every named control *and* sibling must lose on every seed, with a material median gap.
    def accepted(r):
        routes = {x.split("=")[0] for x in r["route_counts"].split("|")}
        return routes <= {"placed","pairs","repaired"} and r["max_candidate_fraction_vs_each_seed_fastest"]<1 and r["median_candidate_fraction_vs_each_seed_fastest"]<=Fraction(9,10)
    decisions=[]; witnessed=[];limits=[]
    for slug,lang,entry,old,new in candidates:
        panel = [r for r in rows if r["algorithm"]==slug and r["language"]==lang and r["control_scope"]=="controls-and-shipped-siblings"]
        historical = {(r["family"],r["n"]):r for r in panel if r["panel"]==old}
        recent = {(r["family"],r["n"]):r for r in panel if r["panel"]==new}
        matches=[]
        for key,r in recent.items():
            p=historical.get(key)
            if p and accepted(p) and accepted(r):
                matches.append((p,r))
                witnessed.append(dict(algorithm=slug,language=lang,entry=entry,family=r["family"],n=r["n"],
                  routes=r["route_counts"],old_panel=old,old_reps=p["pairs"],old_median_fastest_per_rep=p["median_vs_every_trial_control"],
                  old_min_fastest_per_rep=p["floor_vs_every_trial_control"],
                  old_median_candidate_time_fraction=p["median_candidate_fraction_vs_each_seed_fastest"],
                  old_median_elapsed_time_reduction=p["median_elapsed_time_reduction"],
                  fresh_median_candidate_time_fraction=r["median_candidate_fraction_vs_each_seed_fastest"],
                  fresh_median_elapsed_time_reduction=r["median_elapsed_time_reduction"],fresh_panel=new,fresh_reps=r["pairs"],
                  fresh_min_fastest_per_rep=r["floor_vs_every_trial_control"],fresh_median_fastest_per_rep=r["median_vs_every_trial_control"],
                  fastest_by_median=r["best_control"],fresh_paired_min=r["paired_min"],fresh_paired_median=r["paired_median"],
                  fresh_paired_max=r["paired_max"],fresh_candidate_ns_per_key=r["candidate_median_ns_per_key"],
                  fresh_best_control_ns_per_key=r["control_median_ns_per_key"]))
        best=max(matches,key=lambda pair: min(pair[0]["floor_vs_every_trial_control"],pair[1]["floor_vs_every_trial_control"]),default=None)
        old_wins=sum(accepted(r) for r in historical.values())
        recent_wins=sum(accepted(r) for r in recent.values())
        reason=("Matched original and independent confirmation with all available controls."
            if matches else "Initial qualifying result did not repeat at a matched family and size."
            if old_wins else "No qualifying full-panel original win; confirmation supplied no matching witness.")
        d=dict(algorithm=slug,language=lang,entry=entry,decision="qualified" if best else "pending replication" if old_wins or recent_wins else "failed in audited panels",
             old_panel=old,old_cells=len(historical),old_material_wins=old_wins,fresh_panel=new,fresh_cells=len(recent),
             fresh_material_wins=recent_wins,matched_material_wins=len(matches),reason=reason)
        for name in ("family","n","pairs","route_counts","best_control","median_vs_every_trial_control","floor_vs_every_trial_control",
                     "candidate_median_ns_per_key","control_median_ns_per_key","median_candidate_fraction_vs_each_seed_fastest","median_elapsed_time_reduction","paired_min","paired_median","paired_max"):
            d["fresh_"+name]=best[1][name] if best else ""
        d["original_median_vs_every_trial_control"]=best[0]["median_vs_every_trial_control"] if best else ""
        d["original_median_elapsed_time_reduction"]=best[0]["median_elapsed_time_reduction"] if best else ""
        d["original_floor_vs_every_trial_control"]=best[0]["floor_vs_every_trial_control"] if best else ""
        decisions.append(d)
    write(out/"entry-decisions.csv",decisions)
    write(out/"qualifying-cells.csv",witnessed)
    for slug in sorted(FAMILY_SET):
        proofs=[d for d in decisions if d["algorithm"]==slug and d["decision"]=="qualified"]
        limits.append(dict(algorithm=slug,release_tag=slug+"-v0.1.0",
             status="admit these language entries" if proofs else "remove from admitted releases",
             qualified_languages="|".join(r["language"]+(" (optional public native ABI)" if "native" in r["entry"] else "") for r in proofs),
             qualified_entry_count=len(proofs),matching_cells=sum(r["matched_material_wins"] for r in proofs)))
    write(out/"algorithm-decisions.csv",limits)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('repo',type=Path);ap.add_argument('--out',type=Path,default=OUTPUT)
    ap.add_argument('--fresh-root',type=Path,default=OUTPUT)
    a=ap.parse_args();main(a.repo.resolve(),a.out,a.fresh_root.resolve())
