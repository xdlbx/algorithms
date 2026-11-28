import argparse,csv,fcntl,hashlib,sys,subprocess
from pathlib import Path
h=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
for name in ("fixtures","out","lock","repository"):p.add_argument(name,type=Path)
a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
binary=a.out.resolve()/"merge"
subprocess.run(["clang++","-std=c++20","-O3","-mcpu=native",h/"merge.cpp","-o",binary],check=True)
for row in csv.DictReader((a.fixtures/'manifest.csv').open()):
    for arm in ['left','right']:
        assert hashlib.sha256((a.fixtures/row[arm]).read_bytes()).hexdigest()==row['sha_'+arm]
for w in [41,73]:
    with a.lock.resolve().open('a') as lock,(a.out/f'worker-{w}.csv').open('w') as out:
        fcntl.flock(lock,fcntl.LOCK_EX)
        subprocess.run([sys.executable,a.repository/'sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py',binary,a.fixtures,str(w)],check=True,stdout=out)
