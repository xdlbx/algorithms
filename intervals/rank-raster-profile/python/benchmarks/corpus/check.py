"""Generate deterministic, independently checked sparse profiles without timing a method."""
import argparse,csv,hashlib,os
from pathlib import Path
import subprocess
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('fixtures',type=Path);p.add_argument('build',type=Path);a=p.parse_args()
 a.build.mkdir(exist_ok=True,parents=True);exe=(a.build/'oracle').resolve()
 subprocess.run([os.environ.get('CXX','c++'),'-O3','-std=c++17',HERE/'oracle.cpp','-o',exe],check=True)
 with (a.fixtures/'manifest.csv').open() as f, (a.fixtures/'answers.csv').open('w',newline='') as out:
  wr=csv.writer(out,lineterminator='\n');wr.writerow('source,stage,id,n,w,profile'.split(','))
  for r in csv.DictReader(f):
   file=a.fixtures/r['path'];raw=file.read_bytes();assert len(raw)==8*int(r['n']) and hashlib.sha256(raw).hexdigest()==r['sha256']
   profile=subprocess.check_output([exe,file,r['w']],text=True).strip()
   wr.writerow([r[k] for k in ('source','stage','id','n','w')]+[profile])
 print('All independent oracle comparisons passed.')
if __name__=='__main__':main()
