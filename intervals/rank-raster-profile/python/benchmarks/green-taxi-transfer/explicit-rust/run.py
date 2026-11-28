import argparse,csv,fcntl,json,os,random,shutil,subprocess,sys
from pathlib import Path
h=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
for name in ('repo','corpus','out','build','lock'):p.add_argument(name,type=Path)
p.add_argument('--yellow',action='store_true')
a=p.parse_args();root=a.repo.resolve();out=a.out.resolve();b=a.build.resolve()
out.mkdir(exist_ok=True,parents=True);b.mkdir(exist_ok=True,parents=True)
rank=root/'intervals/rank-raster-profile';peak=root/'intervals/peak-pair-profile';study=rank/'python/benchmarks/rust-study'
roles=json.loads((study/'methods.json').read_text())['roles'];extra={f'literal{k}-u16-'+mode:(k,mode=='neon') for k in [4,8,16] for mode in ['scalar','neon']}
for m in extra:roles[m]='independent'
(out/'roles.json').write_text(json.dumps({'rust':roles},indent=2,sort_keys=True)+'\n')
s=(study/'study/bench.rs').read_text().replace('mod controls;','mod controls;\nmod control;').replace('                _ => panic!(),',''.join(f'                "{n}" => control::explicit::<{k},{str(packed).lower()}>,\n' for n,(k,packed) in extra.items())+'                _ => panic!(),')
assert len([m for m in extra if m in s])==6
(b/'bench.rs').write_text(s);shutil.copy2(h/'control.rs',b);shutil.copy2(study/'study/controls.rs',b)
flags=[os.getenv('RUSTC','rustc'),'--edition=2021','-C','opt-level=3','-C','target-cpu=native']
for name,source in [('rank_raster_profile',rank/'rust/src/lib.rs'),('peak_pair_profile',peak/'rust/src/lib.rs')]:
 subprocess.run([*flags,'--crate-type=rlib','--crate-name',name,source,'-o',b/f'lib{name}.rlib'],check=True)
subprocess.run([*flags,b/'bench.rs','--extern',f'rank_raster_profile={b}/librank_raster_profile.rlib','--extern',f'peak_pair_profile={b}/libpeak_pair_profile.rlib','-L',f'dependency={b}','-o',b/'worker'],check=True)
def rows(p):
 with p.open() as f:return list(csv.DictReader(f))
import hashlib
manifest=rows(a.corpus/'manifest.csv');truth={(r['id'],r['w']):r['profile'] for r in rows(a.corpus/'answers.csv')}
for worker in 'AB':
 for arm in (('discovery','confirmation') if a.yellow else ('march','september')):
  rng=random.Random(('yellow-literal-challenge-v1/' if a.yellow else 'green-explicit-v1/')+arm+'/'+worker);cases=[r for r in manifest if r['w']=='60' and r['stage']==arm];rng.shuffle(cases)
  schedule=out/f'{worker}-rust-{arm}-schedule.csv'
  with schedule.open('w',newline='') as f:
   wr=csv.writer(f,lineterminator='\n');wr.writerow(['stage','source','id','w','path','expected','methods','sha256'])
   for r in cases:
    assert hashlib.sha256((a.corpus/r['path']).read_bytes()).hexdigest()==r['sha256']
    ms=sorted(roles);rng.shuffle(ms)
    wr.writerow([arm,r['source'],r['id'],'60',r['path'],truth[r['id'],'60'],'|'.join(ms),r['sha256']])
  with a.lock.resolve().open('a+') as lock,(out/f'{worker}-rust-{arm}.csv').open('w') as f:
   fcntl.flock(lock,fcntl.LOCK_EX);subprocess.run([sys.executable,root/'sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py',b/'worker',a.corpus,schedule,worker],stdout=f,check=True)
