"""Run both fully checked language drivers under the collection timing lock on an existing schedule."""
import argparse,csv,hashlib,subprocess,sys
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('repository','build','fixtures','results'):p.add_argument(name,type=Path)
    a=p.parse_args();a.results.mkdir(parents=True,exist_ok=True)
    lock=a.repository/'sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py'
    for arm in ('discovery','confirmation'):
        directory=a.fixtures/arm;schedule=directory/'schedule.csv'
        for r in csv.DictReader(schedule.open()):
            assert hashlib.sha256((directory/r['path']).read_bytes()).hexdigest()==r['sha256']
            assert len(set(r['methods'].split('|')))in (16,18)
        for lang in ('go','rust'):
            out=a.results/f'{lang}-{arm}.csv'
            if lang=='go':
                with out.open('w') as f:subprocess.run([sys.executable,lock,a.build/'go-bench',schedule],check=True,stdout=f)
            else:subprocess.run([sys.executable,lock,a.build/'target/release/anchor-mask-benchmark',directory,out],check=True)
if __name__=='__main__':main()
