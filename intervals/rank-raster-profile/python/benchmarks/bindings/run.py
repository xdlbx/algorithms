"""Run serialized, fresh workers. Defaults to the frozen research source files."""
import argparse
import csv
import fcntl
from hashlib import sha256
import os
from pathlib import Path
import random
import subprocess
import tempfile
HERE=Path(__file__).resolve().parent
RUBY=HERE.parents[2]/'ruby/benchmarks'
FIX=HERE.parent/'corpus/fixtures'
PURE='pure-rank pure-histogram peak-pair folded-scan residue-sweep'.split()
NP='numpy-hist numpy-hist32 numpy-boundaries numpy-ends numpy-packed-hist'.split()
NATIVE='native-rank native-hist native-bank4 native-bank8 native-merge native-chronological native-shared4 native-shared8 native-shared16'.split()
MODES='cpython cruby pypy cython yjit zjit jruby'.split()

def plan(fixtures,mode,worker,stage):
    with (fixtures/'answers.csv').open() as f:
        expected={(r['source'],r['stage'],r['id'],r['w']):r['profile'] for r in csv.DictReader(f)}
    with (fixtures/'manifest.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if r['stage']==stage and (mode in ('cpython','cruby') or r['id'].endswith('-02'))]
    numpy=mode in ('cpython','cython')
    ffi=True
    names=PURE+(NP if numpy else [])+(NATIVE if ffi else [])
    rng=random.Random(f'rank-raster-bindings-v1/{worker}/{stage}')
    blocks=[(r,rep) for r in rows for rep in ('ordinary','packed')]
    rng.shuffle(blocks)
    output=[]
    for row,rep in blocks:
        for batch in range(3):
            order=[name for name in names if rep!='packed' or name!='numpy-packed-hist'];rng.shuffle(order)
            output.append({**row,'representation':rep,'batch':str(batch+1),'methods':'|'.join(order),
                         'expected':expected[row['source'],row['stage'],row['id'],row['w']]})
    return output

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',required=True,choices=MODES);p.add_argument('--library',required=True,type=Path)
    p.add_argument('--lock',type=Path,required=True);p.add_argument('--fixtures',type=Path,default=FIX)
    p.add_argument('--output',type=Path);p.add_argument('command',nargs=argparse.REMAINDER)
    a=p.parse_args()
    cmd=a.command[1:] if a.command[:1]==['--'] else a.command
    if not cmd:p.error('specify runtime command after --')
    for name,h in [('manifest.csv','20a6f40fe8934f9b26d3f774b7a9aa90d80e74b40424c1dc6e095b22fac58080'),
                   ('answers.csv','6a694a840bc2b7853bb62269d2558ae50548f77925462d5e409e3f8644749c89')]:
        if sha256((a.fixtures/name).read_bytes()).hexdigest()!=h:raise ValueError(name)
    rb=a.mode in ('cruby','yjit','zjit','jruby')
    directory=a.output or ((RUBY if rb else HERE)/'results')
    directory.mkdir(parents=True,exist_ok=True)
    a.lock.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for worker in ('A','B') if a.mode in ('cpython','cruby') else ('A',):
            for stage in ('discovery','confirmation'):
                rows=plan(a.fixtures,a.mode,worker,stage)
                schedule=Path(tmp)/'schedule.csv'
                with schedule.open('w',newline='') as f:
                    out=csv.DictWriter(f,fieldnames=rows[0]);out.writeheader();out.writerows(rows)
                output=directory/f'{a.mode}-{worker}-{stage}.csv'
                with a.lock.open('a') as lock:
                    fcntl.flock(lock,fcntl.LOCK_EX)
                    subprocess.run([*cmd,(RUBY/'worker.rb' if rb else HERE/'worker.py'),a.mode,worker,
                        a.library.resolve(),a.fixtures.resolve(),schedule,output],check=True)
                print(output,flush=True)
if __name__=='__main__': main()
