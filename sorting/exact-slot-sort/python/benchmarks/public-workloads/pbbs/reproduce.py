"""Fetch official sources and reproduce the PBBS subset in a separate work directory."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
PBBS='3932578095bb73a2b5dbf8102ed5ebe3f5041b19'
PARLAY='f8e38c71efc209ff60cf31bce3723e74d3730832'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--work',type=Path,required=True,help='scratch directory, outside the source checkout')
parser.add_argument('--root',type=Path,required=True,help='algorithms checkout containing the Go research ports')
args=parser.parse_args();work=args.work.resolve();root=args.root.resolve()
if work==root or root in work.parents:parser.error('--work must be outside the algorithms checkout')
work.mkdir(parents=True,exist_ok=True)
for name in ('bin','data','results'):(work/name).mkdir(exist_ok=True)
shutil.copytree(HERE/'src',work/'src',dirs_exist_ok=True)
env=dict(os.environ,ALGORITHMS_ROOT=str(root))
def run(cmd,**kwargs):subprocess.run(cmd,check=True,env=env,**kwargs)
up=work/'upstream'
if not up.exists():
    run(['git','init','--quiet',up])
    run(['git','-C',up,'remote','add','origin','https://github.com/cmuparlay/pbbsbench.git'])
    run(['git','-C',up,'sparse-checkout','init','--cone'])
    run(['git','-C',up,'sparse-checkout','set','benchmarks/integerSort','testData/sequenceData','common','docs/benchmarks'])
    run(['git','-C',up,'fetch','--depth=1','--filter=blob:none','origin',PBBS])
    run(['git','-C',up,'checkout','--quiet','--detach',PBBS])
    run(['git','-C',up,'submodule','update','--init','--depth=1','--','parlaylib'])
for repo,pin in [(up,PBBS),(up/'parlaylib',PARLAY)]:
    actual=subprocess.check_output(['git','-C',repo,'rev-parse','HEAD'],text=True).strip()
    if actual!=pin:raise RuntimeError(f'{repo}: expected {pin}, found {actual}')
run(['bash',work/'src/build.sh'])
run([sys.executable,work/'src/port_build.py'])
if not env.get('PBBS_MEAN_LIBRARY'):
    cmake=env.get('CMAKE','cmake');build=work/'abi'
    run([cmake,'-S',root/'sorting/mean-width-pair-sort/cpp/native','-B',build,'-DCMAKE_BUILD_TYPE=Release'])
    run([cmake,'--build',build,'--config','Release'])
    files=[x for x in build.rglob('*') if x.name in ('libmean_width_pair_sort_v1.dylib','libmean_width_pair_sort_v1.so','mean_width_pair_sort_v1.dll')]
    if len(files)!=1:raise RuntimeError('set PBBS_MEAN_LIBRARY to the compiled ABI 1 shared library')
    env['PBBS_MEAN_LIBRARY']=str(files[0])
lock=root/'sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py'
run([sys.executable,work/'src/prepare.py',lock])
for lang in ('cpp','java','rust','go','python','ruby','swift','javascript'):run([sys.executable,work/'src/run_ports.py',lang])
run([sys.executable,work/'src/summarize.py'])
run([env.get("PBBS_PYTHON",sys.executable),work/"src/profile.py"])
run([sys.executable,work/"src/provenance.py"])
