import argparse,csv,fcntl,hashlib,os,random,subprocess,sys
from pathlib import Path
D=Path(__file__).resolve().parent
old='rank-hit aligned-prune unpruned component-prune threshold-windows event-sweep static-hist sliding-envelope certified-profile direct'.split()
extras='rank-max rank-branch rank-tile rank-slide hist-prefix hist-tile bank4 bank8 narrow-bank4 narrow-bank8 sorted-fill sorted-block8 cursor-merge run-hist run-block8 rolling-hist rolling-bank4'.split()
M=old+extras+(D/'newmethods.txt').read_text().split()
RANK=set('rank-max rank-branch rank-tile rank-slide rank-compact rank-repair16 rank-repair32 rank-block16 rank-stream8 rank-islands rank-portable-islands rank-portable-stream8'.split())
fields='family,stage,id,n,w,rep,path,profile,methods'.split(',')
def rows(p):return list(csv.DictReader(p.open()))
def write(p,items):
 with p.open('w',newline='') as f:q=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');q.writeheader();q.writerows(items)
def main():
 p=argparse.ArgumentParser();p.add_argument('phase',choices=['training','new']);p.add_argument('corpus',type=Path);p.add_argument('warm',type=Path,help='old Peak A-warm schedule');p.add_argument('build',type=Path);p.add_argument('out',type=Path);p.add_argument('--lock',type=Path,required=True);p.add_argument('--workers',nargs='+',choices=['A','B'],default=['A','B']);p.add_argument('--prepare-only',action='store_true');a=p.parse_args()
 stage=(a.phase=='training');a.out.mkdir(exist_ok=True,parents=True);s=a.out/'schedules';s.mkdir(exist_ok=True)
 ref=lambda r:tuple(r[k] for k in ['source','stage','id','n','w'])
 expected={ref(r):r['profile'] for r in rows(a.corpus/'answers.csv')}
 manifest=[r for r in rows(a.corpus/'manifest.csv') if r['source']=='taxi']
 if stage:manifest=[r for r in manifest if r['stage']=='discovery']
 if len(manifest)!=(24 if stage else 64):raise ValueError('wrong corpus')
 for r in manifest:
  path=a.corpus/r['path']
  if hashlib.sha256(path.read_bytes()).hexdigest()!=r['sha256']:raise ValueError(path)
 java=Path(os.environ['JAVA_HOME'])/'bin/java';bin=a.build.resolve()
 for worker in a.workers:
  for arm in (('discovery',) if stage else ('discovery','confirmation')):
   block=[];regs=M+([] if stage else ['package-rank'])
   for r in manifest:
    if r['stage']!=arm:continue
    rng=random.Random(f'rrnative/5c15/{a.phase}/{worker}/{arm}/{r["id"]}/{r["w"]}');methods=[m for m in regs if m!='direct' or int(r['n'])*int(r['w'])<=12000000];rng.shuffle(methods)
    block.append(dict(family=r['source'],stage=arm,id=r['id'],n=r['n'],w=r['w'],rep=1,path=str((a.corpus/r['path']).resolve()),profile=expected[ref(r)],methods='|'.join(methods)))
   random.Random(f'rr/blocks/9314/{a.phase}/{worker}/{arm}').shuffle(block)
   file=s/f'{worker}-{arm}.csv';write(file,block)
   warm=[]
   for j,r in enumerate(rows(a.warm)):
    if int(r['w'])>4000:continue
    rng=random.Random(f'rr/warm/{j}');ms=[m for m in regs if m!='direct' or int(r['n'])*int(r['w'])<=12000000];rng.shuffle(ms);r['methods']='|'.join(ms);warm.append(r)
   warmfile=s/f'{worker}-warm.csv';write(warmfile,warm)
   if a.prepare_only:continue
   for lang in ('cpp','java'):
    out=a.out/f'{worker}-{lang}-{arm}.csv';cmd=[bin/'bench',file,out] if lang=='cpp' else [java,'--add-modules','jdk.incubator.vector','-Xms512m','-Xmx512m','-cp',bin,'Bench',warmfile,file,out]
    with a.lock.open('a') as lock:fcntl.flock(lock,fcntl.LOCK_EX);subprocess.run(cmd,check=True)
if __name__=='__main__':main()
