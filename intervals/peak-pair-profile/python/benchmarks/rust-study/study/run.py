"""Compile the dependency-free Rust panel, verify official fixture hashes and time matched queries."""
import argparse,csv,hashlib,os,random,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent
def rows(p):
    with p.open() as f:return list(csv.DictReader(f))
def main():
    p=argparse.ArgumentParser();p.add_argument('rust',type=Path);p.add_argument('corpus',type=Path);p.add_argument('repository',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True,parents=True)
    rustc=os.environ.get('RUSTC','rustc');lib=out/'libpeak_pair_profile.rlib'
    flags=[rustc,'--edition=2021','-C','opt-level=3','-C','target-cpu=native']
    subprocess.run([*flags,'--crate-type=rlib','--crate-name','peak_pair_profile',a.rust/'src/lib.rs','-o',lib],check=True)
    subprocess.run([*flags,H/'bench.rs','--extern',f'peak_pair_profile={lib}','-o',out/'peak-bench'],check=True)
    manifest=rows(a.corpus/'manifest.csv'); answers=rows(a.corpus/'answers.csv')
    def key(r):return tuple(r[k] for k in ('source','stage','id','n','w'))
    oracle={key(r):r['profile'] for r in answers}
    assert len(oracle)==len(manifest) and set(oracle)=={key(r) for r in manifest}
    for r in manifest:
        data=(a.corpus/r['path']).read_bytes();assert len(data)==8*int(r['n']) and hashlib.sha256(data).hexdigest()==r['sha256']
    for worker in ('A','B'):
        rng=random.Random('rust-peak-fixed-27-'+worker)
        for arm in ('discovery','confirmation'):
            cases=[r for r in manifest if r['stage']==arm];rng.shuffle(cases)
            schedule=out/f'{worker}-{arm}-schedule.csv'
            with schedule.open('w',newline='') as f:
                wr=csv.writer(f,lineterminator='\n');wr.writerow(('stage','source','id','w','path','expected','methods'))
                for r in cases:
                    methods=['rank-sectors','rank-global','aligned-prune','all-pairs','point-sweep','folded-envelope','threshold-windows','static-bin-table','isolated-cluster']
                    if int(r['w'])*int(r['n'])<=4_000_000:methods.append('physical')
                    rng.shuffle(methods)
                    wr.writerow([arm,r['source'],r['id'],r['w'],r['path'],oracle[key(r)],'|'.join(methods)])
            with (out/f'{worker}-{arm}.csv').open('w') as f:
                subprocess.run([sys.executable,a.repository/'sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py',out/'peak-bench',a.corpus,schedule,worker],check=True,stdout=f)
if __name__=='__main__':main()
