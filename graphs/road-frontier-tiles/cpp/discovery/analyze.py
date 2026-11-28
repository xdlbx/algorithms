"""Replay all reported distances, grouping, ratios and winners from raw checked query rows."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
from statistics import median

METHODS=('tiles','fifo','frontier','sorted-frontier','gap-parents','gap-levels','lagraph-levels')
PARALLEL=METHODS[4:]

def require(ok,message):
    if not ok: raise ValueError(message)
def load(p):
    with p.open(newline='') as f: return list(csv.DictReader(f))
def save(p,rows,check):
    s=io.StringIO(newline=''); writer=csv.DictWriter(s,fieldnames=rows[0].keys(),lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    if check: require(p.read_text()==s.getvalue(),'stale table '+p.name)
    else: p.write_text(s.getvalue())

def run(path,check):
    env=json.loads((path/'environment.json').read_text()); graph=json.loads((path/'graph.json').read_text())
    require(env['selftest']=='70 complete graph/root/method answers passed','wrong selftest')
    require(graph['archive_sha256']=='450b8733635d887466a2b96b26411f6e62caf7006f8a264f59cf9b5d75cdf549','wrong graph')
    for f,s in env['source_sha256'].items():
        require(hashlib.sha256((Path(__file__).parent/f).read_bytes()).hexdigest()==s,'changed measured source '+f)
    require(len(set(graph['roots']))==8,'source inventory mismatch')
    require(env['workers']['A']['pid']!=env['workers']['B']['pid'],'workers not distinct')
    summaries=[]; roots=[]; methods=[]; truths={}
    for worker in ('A','B'):
        require(env['workers'][worker]['exit']==0,'worker did not complete')
        rows=load(path/('worker-'+worker+'.csv'))
        require(len(rows)==192,'missing or duplicate raw rows')
        setup={r['method']:r for r in load(path/('construction-'+worker+'.csv'))}
        require(set(setup)=={'native','gap','lagraph'},'missing construction row')
        measurements={}
        for idx,r in enumerate(rows):
            panel=r['panel']; name=r['method']; rnd=int(r['round']); k=int(r['root_index'])
            require(r['worker']==worker and int(r['order'])==idx+1 and 0<=k<8 and int(r['source'])==graph['roots'][k],'wrong source/order')
            require((panel=='single' and name in METHODS and 1<=rnd<=3 and (rnd-1)*56<=idx<rnd*56)
                    or (panel=='default' and name in PARALLEL and rnd==1 and idx>=168),'wrong panel or round')
            require(int(r['threads'])==(1 if panel=='single' else int(setup['lagraph' if name=='lagraph-levels' else 'gap']['default_threads'])),'thread mismatch')
            key=panel,k,name,rnd
            require(key not in measurements and int(r['elapsed_ns'])>0 and int(r['workspace_bytes'])>0,'empty or repeated timing')
            measurements[key]=int(r['elapsed_ns'])
            sig=tuple(int(r[n]) for n in ('slots','reached','max_distance','oracle_fingerprint'))
            require(sig[0]==graph['output_id_slots'] and 0<sig[1]<=sig[0] and 0<=sig[2]<sig[1],'invalid output shape')
            require(truths.setdefault(k,sig)==sig,'different full-vector reference across queries')
        local=[]
        for k,source in enumerate(graph['roots']):
            ns={m:median(measurements['single',k,m,r] for r in range(1,4)) for m in METHODS}
            best=min(METHODS[1:],key=ns.get)
            r=dict(worker=worker,root_index=k,source=source,fastest=best,candidate_ns=ns['tiles'],best_ns=ns[best],
                   fifo_ns=ns['fifo'],ratio=ns['tiles']/ns[best],ratio_to_fifo=ns['tiles']/ns['fifo'],
                   reached=truths[k][1],max_distance=truths[k][2])
            local.append(r);roots.append(r)
        ratios=[r['ratio'] for r in local]
        wins=sum(r<1 for r in ratios);ties=sum(r==1 for r in ratios); ratio=median(ratios)
        summaries.append(dict(worker=worker,roots=8,wins=wins,losses=8-wins-ties,ties=ties,median_ratio=ratio,
            median_candidate_ns=median(r['candidate_ns'] for r in local),median_best_ns=median(r['best_ns'] for r in local),
            median_vs_fifo=median(r['ratio_to_fifo'] for r in local),
            winners=json.dumps(dict(sorted(Counter(r['fastest'] for r in local).items())),separators=(',',':')),
            screen_pass=int(ratio<=0.9 and wins==8)))
        for panel,roster,rounds in [('single',METHODS,3),('default',PARALLEL,1)]:
            for name in roster:
                medians=[median(measurements[panel,k,name,r] for r in range(1,rounds+1)) for k in range(8)]
                work=[int(r['workspace_bytes']) for r in rows if r['panel']==panel and r['method']==name]
                numthreads=next(int(r['threads']) for r in rows if r['panel']==panel and r['method']==name)
                methods.append(dict(worker=worker,panel=panel,method=name,threads=numthreads,roots=8,rounds=rounds,
                                    median_ns=median(medians),min_workspace_bytes=min(work),max_workspace_bytes=max(work)))
    for name,rs in [('pairs',roots),('summary',summaries),('methods',methods)]:
        save(path/(name+'.csv'),rs,check)
    print(json.dumps(summaries,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('results',type=Path);p.add_argument('--verify',action='store_true')
    a=p.parse_args();run(a.results,a.verify)
