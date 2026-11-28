import argparse,csv,fcntl,hashlib,json,os,random,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def rows(p):
 with p.open() as f:return list(csv.DictReader(f))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def csvout(p,header,lines):
 with p.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(header.split(','));w.writerows(lines)
def main():
 p=argparse.ArgumentParser()
 for name in ('repo','corpus','out','build','lock'):p.add_argument(name,type=Path)
 a=p.parse_args();repo=a.repo.resolve();corpus=a.corpus.resolve();out=a.out.resolve();build=a.build.resolve()
 for d in [out,build]:d.mkdir(exist_ok=True,parents=True)
 rank=repo/'intervals/rank-raster-profile';peak=repo/'intervals/peak-pair-profile'
 bench=rank/'python/benchmarks';native=bench/'native';rust=bench/'rust-study';cpp=build/'green-cpp';rustbin=build/'green-rust'
 cr=json.loads((native/'qualification.json').read_text());rr=json.loads((rust/'methods.json').read_text())
 assert digest(rank/'cpp/rank_raster_profile.hpp')==next(line.split()[0] for line in (native/'packaged-reattest/FROZEN.sha256').read_text().splitlines() if line.endswith('/cpp/rank_raster_profile.hpp'))
 for line in (rust/'PACKAGED-INPUTS.sha256').read_text().splitlines():
  sha,name=line.split('  ',1);assert digest(rank/name)==sha
 inputPaths=[rank/'cpp/rank_raster_profile.hpp',rank/'rust/src/lib.rs',rank/'rust/src/fallback.rs',peak/'rust/src/lib.rs',rust/'study/bench.rs',rust/'study/controls.rs',native/'qualification.json',rust/'methods.json',native/'explicit-streams/unrolled.hpp',native/'controls.hpp',native/'full_registry.hpp',native/'refined.hpp',peak/'python/benchmarks/native/peak.hpp']
 csvout(out/'source-digests.csv','repository_path,sha256',[(q.relative_to(repo),digest(q)) for q in inputPaths])
 cf=[os.getenv('CXX','clang++'),'-O3','-march=native','-std=c++20','-I',native/'explicit-streams','-I',native,'-I',peak/'python/benchmarks/native','-I',rank/'cpp']
 subprocess.run([*cf,HERE/'worker.cpp','-o',cpp],check=True)
 rf=[os.getenv('RUSTC','rustc'),'--edition=2021','-C','opt-level=3','-C','target-cpu=native']
 pk=build/'libpeak_pair_profile.rlib';rk=build/'librank_raster_profile.rlib'
 subprocess.run([*rf,'--crate-type=rlib','--crate-name','peak_pair_profile',peak/'rust/src/lib.rs','-o',pk],check=True)
 subprocess.run([*rf,'--crate-type=rlib','--crate-name','rank_raster_profile',rank/'rust/src/lib.rs','-o',rk],check=True)
 subprocess.run([*rf,rust/'study/bench.rs','--extern',f'peak_pair_profile={pk}','--extern',f'rank_raster_profile={rk}','-L',f'dependency={build}','-o',rustbin],check=True)
 envtxt=subprocess.check_output([cf[0],'--version'],text=True)+subprocess.check_output([rf[0],'-vV'],text=True)+subprocess.check_output(['uname','-mrs'],text=True)
 if sys.platform=='darwin':envtxt+=subprocess.check_output(['sysctl','-n','machdep.cpu.brand_string'],text=True)
 (out/'environment.txt').write_text(envtxt)
 roles={'cpp':{m:'independent' for m in cr['independent_controls']+cr['additional_independent_controls']},'rust':rr['roles']};roles['cpp'].update({m:'same-rank-overwrite-family' for m in cr['same_algorithm_sensitivities']});roles['cpp'][cr['candidate']]='candidate'
 (out/'roles.json').write_text(json.dumps(roles,indent=2,sort_keys=True)+'\n')
 manifest=rows(corpus/'manifest.csv');truth={(r['id'],r['w']):r['profile'] for r in rows(corpus/'answers.csv')}
 for r in manifest:assert digest(corpus/r['path'])==r['sha256'] and (corpus/r['path']).stat().st_size==int(r['n'])*8
 for worker in ('A','B'):
  for arm in ('march','september'):
   for lang in ('cpp','rust'):
    w='300' if lang=='cpp' else '60'
    rng=random.Random('green-transfer-2018-v1/'+arm+'/'+lang+'/'+worker)
    cases=[r for r in manifest if r['stage']==arm and r['w']==w];rng.shuffle(cases);sc=[]
    for r in cases:
     methods=sorted(roles[lang]);rng.shuffle(methods);expected=truth[r['id'],r['w']]
     if lang=='cpp':sc.append([r['source'],arm,r['id'],r['n'],r['w'],1,r['path'],expected,'|'.join(methods)])
     else:sc.append([arm,r['source'],r['id'],r['w'],r['path'],expected,'|'.join(methods),r['sha256']])
    schedule=out/f'{worker}-{lang}-{arm}-schedule.csv';res=out/f'{worker}-{lang}-{arm}.csv'
    head='family,stage,id,n,w,rep,path,expected,methods' if lang=='cpp' else 'stage,source,id,w,path,expected,methods,sha256'
    csvout(schedule,head,sc)
    with a.lock.resolve().open('a+') as lock:
     fcntl.flock(lock,fcntl.LOCK_EX)
     host=[sys.executable,repo/'sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py']
     if lang=='cpp':subprocess.run([*host,cpp,schedule,res],cwd=corpus,check=True)
     else:
      with res.open('w') as f:subprocess.run([*host,rustbin,corpus,schedule,worker],stdout=f,check=True)
if __name__=='__main__':main()
