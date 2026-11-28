"""Read raw census discovery rows, replay the fixed schedule, and recompute all reported tables."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path
import random
from statistics import median
from zipfile import ZipFile

METHODS=('bracket','merge','branchless','gallop','dispatch','clip-dispatch','dense-dispatch','vector4',
         'pyroaring-build','numpy','python-set','pyroaring-prepared')
RIVALS=METHODS[1:-1]
SEEDS={'A':582013,'B':582014}

def require(ok, msg):
    if not ok: raise ValueError(msg)

def load(path):
    opener=open
    if not path.exists():
        path=Path(str(path)+'.gz')
        opener=gzip.open
    with opener(path,'rt',newline='') as f: return list(csv.DictReader(f))

def output(path,rows,verify):
    import io
    s=io.StringIO(newline=''); w=csv.DictWriter(s,fieldnames=rows[0].keys(),lineterminator='\n')
    w.writeheader(); w.writerows(rows)
    text=s.getvalue()
    if verify: require(path.read_text()==text,'stale derived table '+path.name)
    else: path.write_text(text)

def schedule(worker):
    rng=random.Random(SEEDS[worker])
    for rnd in range(1,4):
        ids=list(range(199)); rng.shuffle(ids)
        for i in ids:
            names=list(METHODS); rng.shuffle(names)
            yield from ((rnd,i,m) for m in names)

def archive_check(path,members,fixtures):
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    require(digest=='dee51384493553b393d0fb50d0d6db9d41c7292dbc54b6a34fd3cfd5413a2326','incorrect ZIP digest')
    with ZipFile(path) as z:
        require(set(z.namelist())=={m['member'] for m in members},'unexpected ZIP members')
        previous=None
        for i,m in enumerate(members):
            raw=z.read(m['member'])
            require(hashlib.sha256(raw).hexdigest()==m['text_sha256'],'member digest differs')
            xs=list(map(int,raw.strip().split(b',')))
            present=set(xs)
            require(len(xs)==len(present)==int(m['n']) and xs==sorted(xs) and
                    all(0<=v<2**32 for v in xs),'incorrect archive operand')
            if previous is not None:
                require(len(previous.intersection(present))==int(fixtures[i-1]['expected']),'incorrect oracle cardinality')
            previous=present

def analyze(root,verify,archive):
    members=load(root/'members.csv'); fixtures=load(root/'fixtures.csv')
    require(len(members)==200 and len(fixtures)==199,'wrong corpus dimensions')
    for i,m in enumerate(members):
        require(int(m['id'])==i and m['member']==f'census-income.csv{i}.txt' and len(m['text_sha256'])==64,'wrong member')
    for i,p in enumerate(fixtures):
        require(tuple(map(int,[p['i'],p['left'],p['right'],p['group']]))==(i,i,i+1,1+8*i//199),'wrong pair')
        require(p['left_n']==members[i]['n'] and p['right_n']==members[i+1]['n'],'mismatched lengths')
        require(0<=int(p['expected'])<=min(int(p['left_n']),int(p['right_n'])),'invalid oracle cardinality')

    info=json.loads((root/'environment.json').read_text())
    for name,digest in info['source_sha256'].items():
        require(hashlib.sha256((Path(__file__).parent/name).read_bytes()).hexdigest()==digest,'changed timed source '+name)
    if archive: archive_check(archive,members,fixtures)
    detail=[]; totals=[]; bymethod=[]; groups=[]; pids=set()
    for worker in SEEDS:
        rows=load(root/('worker-'+worker+'.csv')); measurements=defaultdict(list); unresolved=set(); totalcalls=0
        require(len(rows)==199*12*3,'incomplete timing data')
        ids={r['pid'] for r in rows}
        require(len(ids)==1 and not pids.intersection(ids),'process identity changed or reused')
        pids.update(ids)
        for pos,(r,(rnd,i,name)) in enumerate(zip(rows,schedule(worker)),1):
            require((r['worker'],int(r['round']),int(r['i']),r['method'],int(r['order']))==(worker,rnd,i,name,pos),
                    'wrong randomized schedule')
            p=fixtures[i]; require(r['expected']==p['expected'] and r['group']==p['group'],'wrong oracle/group')
            elapsed,calls=int(r['elapsed_ns']),int(r['calls'])
            require(elapsed>0 and 3<=calls<=8192,'invalid timer values')
            resolved=elapsed>=500000
            require(int(r['resolved'])==int(resolved) and (resolved or calls==8192),'invalid timer-resolution flag')
            if not resolved: unresolved.add((i,name))
            measurements[i,name].append(elapsed/calls); totalcalls+=calls
        paired=[]
        for i,p in enumerate(fixtures):
            times={m:median(measurements[i,m]) for m in METHODS}
            best=min(RIVALS,key=times.get); candidate=times['bracket']
            row=dict(worker=worker,i=i,group=int(p['group']),route=p['route'],expected=int(p['expected']),fastest=best,
                     candidate_ns=candidate,fastest_ns=times[best],ratio=candidate/times[best],
                     prepared_ns=times['pyroaring-prepared'],clip_dispatch_ratio=candidate/times['clip-dispatch'],
                     resolved=int(all((i,m) not in unresolved for m in METHODS[:-1])))
            paired.append(row)
        detail+=paired
        def summarize(g,xs):
            wins=sum(r['ratio']<1 for r in xs); ties=sum(r['ratio']==1 for r in xs)
            return dict(worker=worker,group=g,pairs=len(xs),wins=wins,losses=len(xs)-wins-ties,ties=ties,
                        median_ratio=median(r['ratio'] for r in xs),
                        median_candidate_ns=median(r['candidate_ns'] for r in xs),
                        median_fastest_ns=median(r['fastest_ns'] for r in xs),
                        resolved=sum(r['resolved'] for r in xs),
                        fastest_counts=json.dumps(dict(sorted(Counter(r['fastest'] for r in xs).items())),separators=(',',':')))
        local=[summarize(g,[r for r in paired if r['group']==g]) for g in range(1,9)]
        groups.extend(local)
        overall=summarize('all',paired)
        overall.update(groups_won=sum(r['median_ratio']<1 for r in local),
                       median_vs_clip_dispatch=median(r['clip_dispatch_ratio'] for r in paired),
                       timed_calls=totalcalls,raw_batches=len(rows),unresolved_batches=sum(int(r['resolved'])==0 for r in rows),
                       screen_pass=int(overall['resolved']==199 and overall['median_ratio']<=0.90 and
                                       all(r['median_ratio']<1 for r in local)))
        totals.append(overall)
        for m in METHODS:
            vals=[median(measurements[i,m]) for i in range(199)]
            bymethod.append(dict(worker=worker,method=m,panel='prepared' if m==METHODS[-1] else 'one-shot',
                                 fixtures=len(vals),median_ns=median(vals),
                                 median_candidate_over_method=median(r['candidate_ns']/t for r,t in zip(paired,vals)),
                                 candidate_faster=sum(r['candidate_ns']<t for r,t in zip(paired,vals))))
    for name,data in [('pairs',detail),('groups',groups),('summary',totals),('methods',bymethod)]:
        output(root/(name+'.csv'),data,verify)
    print(json.dumps(dict(discovery_pass=all(r['screen_pass'] for r in totals),
                          source_routes=Counter(p['route'] for p in fixtures),workers=totals),indent=2))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('results',type=Path); ap.add_argument('--verify',action='store_true')
    ap.add_argument('--archive',type=Path,help='independently recompute all corpus digests, lengths and oracle counts')
    args=ap.parse_args();analyze(args.results,args.verify,args.archive)
