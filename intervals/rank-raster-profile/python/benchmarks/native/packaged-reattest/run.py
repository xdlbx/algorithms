"""Reattest the checked C++ public entry against every comparator from the expanded panel."""
import argparse,csv,fcntl,os,random,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;N=H.parent
P=argparse.ArgumentParser();P.add_argument('repo',type=Path);P.add_argument('previous_build',type=Path,help='strongest-control expanded build directory');P.add_argument('previous_schedules',type=Path);P.add_argument('out',type=Path);P.add_argument('--lock',type=Path,required=True);P.add_argument('--prepare-only',action='store_true');a=P.parse_args()
repo=a.repo.resolve();out=a.out.resolve();out.mkdir(exist_ok=True,parents=True);b=out.parent/'build';b.mkdir(exist_ok=True);s=out/'schedules';s.mkdir(exist_ok=True)
peak=repo/'intervals/peak-pair-profile/python/benchmarks/native';cpp=repo/'intervals/rank-raster-profile/cpp'
for stem in ('bench','verify'):
 text=(a.previous_build/(stem+'.cpp')).read_text();(b/(stem+'.cpp')).write_text(text)
 subprocess.run([os.getenv('CXX','c++'),'-O3','-march=native','-std=c++20','-I',N/'explicit-streams','-I',N,'-I',peak,'-I',cpp,b/(stem+'.cpp'),'-o',b/stem],check=True)
subprocess.run([b/'verify'],check=True)
for worker in ('A','B'):
 for arm in ('discovery','confirmation'):
  rows=list(csv.DictReader((a.previous_schedules/f'{worker}-{arm}.csv').open()))
  for r in rows:
   ms=r['methods'].split('|');random.Random(f'guard-source-111b/{worker}/{arm}/{r["id"]}/{r["w"]}').shuffle(ms);r['methods']='|'.join(ms)
  random.Random(f'guard-blocks-993a/{worker}/{arm}').shuffle(rows)
  file=s/f'{worker}-{arm}.csv'
  with file.open('w',newline='') as f:q=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');q.writeheader();q.writerows(rows)
  if a.prepare_only:continue
  with a.lock.open('a') as lock:fcntl.flock(lock,fcntl.LOCK_EX);subprocess.run([b/'bench',file,out/f'{worker}-cpp-{arm}.csv'],check=True)
