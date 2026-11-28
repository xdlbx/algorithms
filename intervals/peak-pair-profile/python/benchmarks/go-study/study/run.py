"""Compile isolated Go candidate and comparators, verify public inputs and time every scheduled call."""
import argparse,csv,fcntl,hashlib,os,random,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def rows(p):
 with p.open() as f:return list(csv.DictReader(f))
def main():
 p=argparse.ArgumentParser()
 for name in ['go_src','corpus','repository','out','lock']:p.add_argument(name,type=Path)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True); out=a.out.resolve();tmp=out/'build';tmp.mkdir(exist_ok=True);(tmp/'cmd/worker').mkdir(parents=True,exist_ok=True)
 for file in ['profile.go','profile_test.go','go.mod']:shutil.copy2(a.go_src/file,tmp/file)
 for file in ['controls.go','controls_test.go']:shutil.copy2(ROOT/file,tmp/file)
 shutil.copy2(ROOT/'worker.go',tmp/'cmd/worker/main.go')
 go=os.environ.get('GO','go');env={**os.environ,'GOMAXPROCS':'1','GOGC':'100','GOWORK':'off','GOPROXY':'off'}
 with (out/'correctness.log').open('w') as f:subprocess.run([go,'test','-count=1','./...'],cwd=tmp,env=env,stdout=f,check=True)
 subprocess.run([go,'build','-trimpath','-o',out/'worker','./cmd/worker'],cwd=tmp,env=env,check=True)
 m=rows(a.corpus/'manifest.csv');truth=rows(a.corpus/'answers.csv')
 key=lambda r:tuple(r[h] for h in ('stage','source','id','n','w'))
 oracle={key(r):r['profile'] for r in truth};assert len(m)==len(oracle)==96 and set(oracle)=={key(r) for r in m}
 for r in m:
  data=(a.corpus/r['path']).read_bytes();assert hashlib.sha256(data).hexdigest()==r['sha256'] and len(data)==8*int(r['n'])
 for worker in 'AB':
  rng=random.Random('peak-pair-go-fixed-27-'+worker)
  for arm in ('discovery','confirmation'):
   cases=[r for r in m if r['stage']==arm];rng.shuffle(cases);schedule=out/f'{worker}-{arm}-schedule.csv'
   with schedule.open('w',newline='') as f:
    wr=csv.writer(f,lineterminator='\n');wr.writerow(['stage','source','id','w','path','expected','methods','sha256'])
    for r in cases:
     methods=['rank-sectors','rank-global','aligned-prune','all-pairs','point-sweep','folded-envelope','threshold-windows','isolated-cluster','static-bin-table','dense-rank','dense-freq8']
     if int(r['w'])*int(r['n'])<=4_000_000:methods.append('physical')
     rng.shuffle(methods);wr.writerow([arm,r['source'],r['id'],r['w'],r['path'],oracle[key(r)],'|'.join(methods),r['sha256']])
   with a.lock.resolve().open('a+') as lock,(out/f'{worker}-{arm}.csv').open('w') as f:
    fcntl.flock(lock,fcntl.LOCK_EX)
    subprocess.run([sys.executable,a.repository/'sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py',out/'worker',a.corpus,schedule,worker],env=env,stdout=f,check=True)
if __name__=='__main__':main()
