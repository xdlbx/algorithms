import argparse, csv, hashlib, os, random, sys
from array import array
from pathlib import Path

QUAL = {('nondyadic_triple',65536), ('stride_three',65536),('trace_seconds',4096),('trace_seconds',65536),
        ('one_late',4096),('one_late',65536),('two_late',4096)}
NATIVE = {('stride_three',65536), ('trace_seconds',65536)}
HOSTILE=('duplicate_cadence','gapped_cadence','uniform64','range_outlier')
BASE=0x82ac000000000000

def generate(name,n,rng,clock):
    if name=='trace_seconds': xs=list(clock[:n])
    elif name=='stride_three': xs=[BASE+3*i for i in range(n)]
    elif name=='nondyadic_triple':
        lo=BASE//40*40+5;xs=[lo+5*i+rng.randrange(5) for i in range(n)]
        xs[:3]=[lo+3,lo+5,lo+10]
    elif name in ('one_late','two_late'):
        k=1 if name=='one_late' else 2
        xs=[BASE+(i<<16)+rng.randrange(1<<16) for i in range(n)]
        extra=[xs[2+j]^1 for j in range(k)];del xs[2+k:2+2*k]
        rng.shuffle(xs);return xs+extra
    elif name=='duplicate_cadence':
        xs=[BASE+60*i for i in range(n)];xs[n//2]=xs[n//2+1]
    elif name=='gapped_cadence':
        subset=sorted(rng.sample(range(1,n*2-1),n-2));xs=[BASE+60*i for i in (0,*subset,n*2-1)]
    elif name=='uniform64':return [rng.getrandbits(64) for _ in range(n)]
    elif name=='range_outlier':
        xs=[rng.randrange(1<<16) for _ in range(n)];xs[:2]=[0,2**64-1]
    else:raise ValueError(name)
    rng.shuffle(xs);return xs

def main(repo,old5,old9,out):
    out.mkdir(parents=True,exist_ok=True)
    fw=[(family,n) for family,n in sorted(QUAL)]
    clock=array('Q');clock.frombytes((repo/'sorting/exact-slot-sort/python/benchmarks/fixtures/source/seconds.bin').read_bytes())
    if sys.byteorder!='little':clock.byteswap()
    rows=[];blobs=set()
    for panel,seeds,old in [('old5',5,old5),('old9',9,old9),('challengeA',9,None),('challengeB',9,None)]:
        historical={} if old is None else {(r['family'],int(r['n']),int(r['rep'])):r for r in csv.DictReader((old/'manifest.csv').open())}
        for fam,n in fw+([] if old else [(f,4096) for f in HOSTILE]):
            for seed in range(seeds+1):
                path=out/f'{panel}-{fam}-{n}-{seed}.u64le'
                if old:
                    r=historical[fam,n,seed];raw=(old/r['path']).read_bytes();sha=r['sha256']
                    assert hashlib.sha256(raw).hexdigest()==sha
                else:
                    rng=random.Random(int.from_bytes(hashlib.sha256(f'2026-11-27/wider-domain-audit/v1/{panel}/{fam}/{n}/{seed}'.encode()).digest(),'big'))
                    a=array('Q',generate(fam,n,rng,clock))
                    if sys.byteorder!='little':a.byteswap()
                    raw=a.tobytes();sha=hashlib.sha256(raw).hexdigest()
                    assert sha not in blobs
                blobs.add(sha);path.write_bytes(raw)
                for round_id in ([0] if seed==0 else [1,2,3]):
                    # Rounds are complete fixture passes interleaved with other families/seeds.
                    rep=0 if seed==0 else (round_id-1)*9+seed
                    rows.append((panel+'__'+fam,n,rep,path.name,sha,panel,fam,seed,round_id))
    keys=['family','n','rep','path','sha256','panel','original_family','seed','round']
    for sub,native in [('compiled',False),('native',True)]:
        dest=out/sub;dest.mkdir(exist_ok=True)
        with (dest/'manifest.csv').open('w',newline='') as stream:
            w=csv.writer(stream,lineterminator='\n');w.writerow(keys[:5])
            for r in rows:
                if native and (r[6],r[1]) not in NATIVE and r[6] not in HOSTILE:continue
                w.writerow((*r[:3],'../'+r[3],r[4]))
    with (out/'records.csv').open('w',newline='') as s:
        w=csv.writer(s,lineterminator='\n');w.writerow(keys);w.writerows(rows)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ['repo','old5','old9','out']:p.add_argument(key,type=Path)
    main(**vars(p.parse_args()))
