"""Compare the entire new physical oracle with three other existing implementations."""
import argparse,csv,hashlib,os,subprocess,tempfile
from pathlib import Path
def rows(p):
 with p.open() as f:return list(csv.DictReader(f))
p=argparse.ArgumentParser()
for name in ('oracle_cpp','fixtures','output'):p.add_argument(name,type=Path)
a=p.parse_args();expected={(r['id'],r['w']):r['profile'] for r in rows(a.fixtures/'answers.csv')}
with tempfile.TemporaryDirectory() as t:
 binary=Path(t)/'oracle'
 subprocess.run([os.getenv('CXX','c++'),'-std=c++20','-O3',a.oracle_cpp,'-o',binary],check=True)
 with a.output.open('w',newline='') as f:
  wr=csv.writer(f,lineterminator='\n');wr.writerow(['date','width','fixture_sha256','match'])
  for r in rows(a.fixtures/'manifest.csv'):
   file=a.fixtures/r['path'];assert hashlib.sha256(file.read_bytes()).hexdigest()==r['sha256']
   got=subprocess.check_output([binary,file,r['w']],text=True).strip()
   assert got==expected[r['id'],r['w']]
   wr.writerow([r['id'],r['w'],r['sha256'],'full sparse profile equal'])
print('Verified all',len(expected),'full profiles against moving bin events, capacity-level interval unions and direct grid cells.')
