"""Drive one fresh worker per stage and repeat. Run without checking out the archives."""
import argparse
import csv
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
RUBY=HERE.parents[2]/'ruby/benchmarks/recorded-holdout'
FIXTURES=HERE.parent/'prior/fixtures'
METHODS=('anchor-mask phase-window anchor-scalar anchor-difference endpoint-sweep dense-difference bitset direct '
         'early-proof separated crowded unfolded-word survivor-word span-guard run-fold excursion-fold drawdown-probe progression-guard').split()
REDUCED={('ecg','640','8'),('cluster','50','4'),('meter','61','1')}

def schedule(fixtures,stage,worker,reduced):
    ids=['source','stage','id','n','w','c']
    with (fixtures/'answers.csv').open() as f:
        answers={tuple(row[k] for k in ids):row['expected'] for row in csv.DictReader(f)}
    with (fixtures/'manifest.csv').open() as f:
        rows=[row for row in csv.DictReader(f) if row['stage']==stage and
              (not reduced or (row['source'],row['w'],row['c']) in REDUCED)]
    rng=random.Random(f'cadence-host-ports-v1/{stage}/{worker}')
    rng.shuffle(rows)
    for row in rows:
        row['expected']=answers[tuple(row[k] for k in ids)]
        order=METHODS.copy()
        rng.shuffle(order)
        row['methods']='|'.join(order)
    return rows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',required=True,choices='cpython pypy cython cruby yjit zjit jruby'.split())
    p.add_argument('--fixtures',type=Path,default=FIXTURES)
    p.add_argument('--lock',type=Path,required=True)
    p.add_argument('--output',type=Path)
    p.add_argument('runtime',nargs=argparse.REMAINDER,help='interpreter command after --')
    a=p.parse_args()
    ruby=a.mode in ('cruby','yjit','zjit','jruby')
    primary=a.mode in ('cpython','cruby')
    runtime=a.runtime[1:] if a.runtime[:1]==['--'] else a.runtime
    if not runtime: p.error('supply executable and runtime flags after --')
    directory=a.output or ((RUBY if ruby else HERE)/'results')
    directory.mkdir(exist_ok=True,parents=True)
    fixture_hash=sha256((a.fixtures/'manifest.csv').read_bytes()).hexdigest()
    assert fixture_hash=='b01692d4f7e9228e84229e39af5f31351821fa239dc3228a2d2b9bbe0a073d44'
    assert sha256((a.fixtures/'answers.csv').read_bytes()).hexdigest()=='1298f11390bc4e0769fd66ef743e880a766377b239fb8d22ef333a1aa3b85fba'
    a.lock.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for worker in ('A','B') if primary else ('A',):
            for stage in ('discovery','confirmation'):
                rows=schedule(a.fixtures,stage,worker,not primary)
                sched=Path(tmp)/'schedule.csv'
                with sched.open('w',newline='') as f:
                    wr=csv.DictWriter(f,fieldnames=rows[0].keys());wr.writeheader();wr.writerows(rows)
                output=directory/f'{a.mode}-{worker}-{stage}.csv'
                with a.lock.open('a') as lock:
                    fcntl.flock(lock,fcntl.LOCK_EX)
                    subprocess.run([*runtime,(RUBY/'worker.rb' if ruby else HERE/'worker.py'),a.mode,worker,sched,a.fixtures.resolve(),output],check=True)
                print(output,flush=True)
if __name__=='__main__': main()
