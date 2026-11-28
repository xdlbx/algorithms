import argparse,csv,fcntl,os,random,subprocess
from pathlib import Path
D=Path(__file__).resolve().parent;native=D.parent
p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('primary_build',type=Path);p.add_argument('schedules',type=Path);p.add_argument('dest',type=Path);p.add_argument('--lock',type=Path,required=True);a=p.parse_args();root=a.repo.resolve();s=a.schedules.resolve();out=a.dest.resolve();out.mkdir(parents=True,exist_ok=True)
b=out.parent/'build';b.mkdir(exist_ok=True);primary=a.primary_build.resolve()
peak=root/'intervals/peak-pair-profile/python/benchmarks/native';rank=root/'intervals/rank-raster-profile';java=Path(os.environ['JAVA_HOME'])/'bin'
for code in ('bench.cpp','verify.cpp','Bench.java','Verify.java'):
 txt=(primary/code).read_text().replace('"full_registry.hpp"','"unrolled.hpp"').replace('registry.at','unrolled_registry.at').replace('fn]:registry','fn]:unrolled_registry').replace('FullRegistry.methods','Unrolled.methods')
 (b/code).write_text(txt)
for stem in ('bench','verify'):
 subprocess.run([os.getenv('CXX','c++'),'-O3','-march=native','-std=c++20','-I',D,'-I',native,'-I',peak,'-I',rank/'cpp',b/(stem+'.cpp'),'-o',b/stem],check=True)
subprocess.run([java/'javac','--add-modules','jdk.incubator.vector','-cp',primary,'-d',b,D/'Unrolled.java',b/'Bench.java',b/'Verify.java'],check=True)
cp=f'{b}:{primary}'
for cmd in [[b/'verify'],[java/'java','--add-modules','jdk.incubator.vector','-Xmx512m','-cp',cp,'Verify']]:subprocess.run(cmd,check=True)
added=(D/'added.txt').read_text().split();sch=b/'schedules';sch.mkdir(exist_ok=True)
for worker in ('A','B'):
 for arm in ('warm','discovery','confirmation'):
  rows=list(csv.DictReader((s/f'{worker}-{arm}.csv').open()))
  for r in rows:
   ms=r['methods'].split('|')+added;random.Random(f"explicit-census/1167f/{worker}/{arm}/{r['id']}/{r['w']}").shuffle(ms);r['methods']='|'.join(ms)
  random.Random(f'explicit-cases/21des/{worker}/{arm}').shuffle(rows)
  with (sch/f'{worker}-{arm}.csv').open('w',newline='') as f:wr=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');wr.writeheader();wr.writerows(rows)
 for arm in ('discovery','confirmation'):
  for lang in ('cpp','java'):
   dst=out/f'{worker}-{lang}-{arm}.csv';schedule=sch/f'{worker}-{arm}.csv'
   cmd=[b/'bench',schedule,dst] if lang=='cpp' else [java/'java','--add-modules','jdk.incubator.vector','-Xms512m','-Xmx512m','-cp',cp,'Bench',sch/f'{worker}-warm.csv',schedule,dst]
   with a.lock.open('a') as f:fcntl.flock(f,fcntl.LOCK_EX);subprocess.run(cmd,check=True)
