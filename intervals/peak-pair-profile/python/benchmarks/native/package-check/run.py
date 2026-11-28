"""Pair packaged entry points with their frozen counterparts, checking every complete return."""
import argparse,csv,fcntl,os,random,shutil,subprocess
from pathlib import Path
P=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('peak',type=Path,help='prepared Peak benchmark directory');p.add_argument('cadence',type=Path,help='prepared Cadence benchmark directory');p.add_argument('build',type=Path);p.add_argument('results',type=Path);p.add_argument('--lock',type=Path,required=True);a=p.parse_args()
repo=a.repo.resolve();peak=a.peak.resolve();cad=a.cadence.resolve();b=a.build.resolve();b.mkdir(exist_ok=True,parents=True);a.results.mkdir(exist_ok=True,parents=True)
c0=repo/'intervals/cadence-fold-counter';p0=repo/'intervals/peak-pair-profile'
java=Path(os.environ['JAVA_HOME'])/'bin'
subprocess.run([java/'javac','--release','17','-d',b,c0/'java/CadenceFoldCounter.java',p0/'java/PeakPairProfile.java',repo/'intervals/phase-window-counter/java/PhaseWindowCounter.java',peak/'Peak.java',peak/'Envelope.java',cad/'Cadence.java',P/'PackageBench.java'],check=True)
subprocess.run([os.getenv('CXX','c++'),'-O3','-march=native','-std=c++20','-I',peak,'-I',cad,'-I',p0/'cpp','-I',c0/'cpp',P/'compare.cpp','-o',b/'compare'],check=True)
def csvread(p):return list(csv.DictReader(p.open()))
def write(p,rows):
 with p.open('w',newline='') as f:wr=csv.writer(f,lineterminator='\n');wr.writerow('algorithm,source,stage,id,n,w,c,path,expected,worker,order'.split(','));wr.writerows(rows)
for worker in ('A','B'):
 rows=[];warms=[]
 for arm in ('discovery','confirmation','warm'):
  for row in csvread(peak/'schedules'/f'{worker}-{arm}.csv'):
   if row['rep']=='0':continue
   record=['peak',row['family'],arm,row['id'],row['n'],row['w'],0,row['path'],row['profile']]
   (warms if arm=='warm' else rows).append(record)
  folders=[cad/'fixtures'/arm]
  if arm!='warm':folders.append(cad/'heldout'/worker/'fixtures'/arm)
  for d in folders:
   for row in csvread(d/'schedule.csv'):
    if row['rep']=='0':continue
    record=['cadence',('heldout_' if 'heldout' in d.parts else 'original_')+row['family'],arm,row['rep'],row['n'],row['w'],row['c'],str(d/row['path']),row['expected']]
    (warms if arm=='warm' else rows).append(record)
 for data in (rows,warms):
  random.Random('package-parity/'+worker).shuffle(data)
  for i,r in enumerate(data):
   order=['frozen','package'];random.Random('pkg-cx/'+worker+'/'+str(i)).shuffle(order);r.extend([worker,'|'.join(order)])
 write(b/f'{worker}.csv',rows);write(b/f'{worker}-warm.csv',warms[:40])
 for lang in ('cpp','java'):
  out=a.results/f'{worker}-{lang}.csv';cmd=[b/'compare',b/f'{worker}.csv',out] if lang=='cpp' else [java/'java','-Xms512m','-Xmx512m','-cp',b,'PackageBench',b/f'{worker}-warm.csv',b/f'{worker}.csv',out]
  with a.lock.open('a') as lock:fcntl.flock(lock,fcntl.LOCK_EX);subprocess.run(cmd,check=True)
