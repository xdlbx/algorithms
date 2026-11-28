"""Compile the dependency-free Rust panel, verify official fixture hashes and time matched queries."""
import argparse,csv,fcntl,hashlib,os,random,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent
def rows(p):
    with p.open() as f:return list(csv.DictReader(f))
def main():
    p=argparse.ArgumentParser();p.add_argument('rust',type=Path);p.add_argument('peak',type=Path);p.add_argument('corpus',type=Path);p.add_argument('repository',type=Path);p.add_argument('out',type=Path);p.add_argument('--lock',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True,parents=True)
    rustc=os.environ.get('RUSTC','rustc');lib=out/'libpeak_pair_profile.rlib'
    flags=[rustc,'--edition=2021','-C','opt-level=3','-C','target-cpu=native']
    subprocess.run([*flags,'--crate-type=rlib','--crate-name','peak_pair_profile',a.peak/'src/lib.rs','-o',lib],check=True)
    rank=out/'librank_raster_profile.rlib'
    subprocess.run([*flags,'--crate-type=rlib','--crate-name','rank_raster_profile',a.rust/'src/lib.rs','--extern',f'peak_pair_profile={lib}','-L',f'dependency={out}','-o',rank],check=True)
    subprocess.run([*flags,H/'bench.rs','-L',f'dependency={out}','--extern',f'rank_raster_profile={rank}','--extern',f'peak_pair_profile={lib}','-o',out/'peak-bench'],check=True)
    manifest=[r for r in rows(a.corpus/'manifest.csv') if r['source']=='taxi']; answers=[r for r in rows(a.corpus/'answers.csv') if r['source']=='taxi']; assert manifest and answers
    def key(r):return tuple(r[k] for k in ('source','stage','id','n','w'))
    oracle={key(r):r['profile'] for r in answers}
    assert len(oracle)==len(manifest) and set(oracle)=={key(r) for r in manifest}
    for r in manifest:
        data=(a.corpus/r['path']).read_bytes();assert len(data)==8*int(r['n']) and hashlib.sha256(data).hexdigest()==r['sha256']
    for worker in ('A','B'):
        rng=random.Random('rust-rank-raster-prespecified-'+worker)
        for arm in ('discovery','confirmation'):
            cases=[r for r in manifest if r['stage']==arm];rng.shuffle(cases)
            schedule=out/f'{worker}-{arm}-schedule.csv'
            with schedule.open('w',newline='') as f:
                wr=csv.writer(f,lineterminator='\n');wr.writerow(('stage','source','id','w','path','expected','methods','sha256'))
                for r in cases:
                    methods=['rank16-skip', 'rank16-special', 'rank16-special-skip', 'freq16-vector1', 'freq16-vector4', 'freq16-vector16', 'freq16-vector-banks4', 'freq16-special8', 'freq16-special4']+['rank16', 'rank16x8', 'freq16x8', 'freq16x16', 'rank16x16', 'freq16banks4', 'rank16-vector', 'freq16-vector8']+['rank-lanes4', 'rank-lanes8', 'freq-lanes4', 'freq-lanes8', 'freq-banks4', 'freq-banks8', 'rank-run-ends']+['rank-max', 'rank-branch', 'rank-tile', 'frequency-prefix', 'sorted-fill', 'chronological-dense', 'rank-sectors', 'point-sweep', 'folded-envelope', 'static-bin-table']
                    if int(r['w'])*int(r['n'])<=4_000_000:methods.append('physical')
                    rng.shuffle(methods)
                    wr.writerow([arm,r['source'],r['id'],r['w'],r['path'],oracle[key(r)],'|'.join(methods),r['sha256']])
            with (out/f'{worker}-{arm}.csv').open('w') as f, a.lock.resolve().open('a+') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX)
                subprocess.run([sys.executable,a.repository/'sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py',out/'peak-bench',a.corpus,schedule,worker],check=True,stdout=f)
if __name__=='__main__':main()
