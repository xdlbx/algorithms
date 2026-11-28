"""Prepare the pinned PA graph and run both frozen single-thread and default-thread panels."""
import argparse
from datetime import datetime,timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent

def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def time_utc(): return datetime.now(timezone.utc).isoformat()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',type=Path,required=True); p.add_argument('--build',type=Path,required=True)
    p.add_argument('--gapbs',type=Path,required=True); p.add_argument('--lagraph-prefix',type=Path,required=True)
    p.add_argument('--omp-include',type=Path,required=True); p.add_argument('--lock',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(); out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()): raise ValueError('use a fresh results directory')
    build=a.build.resolve(); build.mkdir(parents=True,exist_ok=True)
    env=os.environ.copy()
    # Library defaults are observed in each new process, separate from our explicit primary setting.
    for name in ('OMP_NUM_THREADS','OMP_THREAD_LIMIT','OMP_DYNAMIC'): env.pop(name,None)
    cache=build/'jit';cache.mkdir(exist_ok=True);env['XDG_CACHE_HOME']=str(cache)
    subprocess.run([HERE/'build-worker.sh',build,a.gapbs.resolve(),a.lagraph_prefix.resolve(),a.omp_include.resolve()],
                   env=env,check=True)
    exe=build/'road-worker'
    compiled_files=('PLAN.md','gap_source.py','build-worker.sh','traversal.hpp','worker.cpp','lagraph_adapter.cpp',
                    'lagraph_adapter.hpp','prepare.py','run.py')
    receipt=dict(commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=HERE,text=True).strip(),
                 machine=platform.platform(),cpu=subprocess.check_output(['sysctl','-n','machdep.cpu.brand_string'],text=True).strip(),
                 power=subprocess.check_output(['pmset','-g','batt'],text=True).splitlines()[0],
                 compiler=subprocess.check_output([env.get('CXX','clang++'),'--version'],text=True).strip(),
                 cpp_flags='-std=c++20 -O3 -DNDEBUG -mcpu=native -Xpreprocessor -fopenmp',workers={},
                 executable_sha256=digest(exe),gap_bfs_sha256=digest(a.gapbs/'src/bfs.cc'),gap_adaptation_sha256=digest(build/'gap_distance.inc'),
                 source_sha256={x:digest(HERE/x) for x in compiled_files},
                 library_sha256={n:digest(a.lagraph_prefix/'lib'/n) for n in ('liblagraph.a','libgraphblas.dylib','libomp.dylib')},
                 selftest=subprocess.check_output([exe,'--check'],env=env,text=True).strip())
    with a.lock.open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        subprocess.run([sys.executable,HERE/'prepare.py',a.archive.resolve(),build],env=env,check=True)
        shutil.copyfile(build/'graph.json',out/'graph.json')
        for w in ('A','B'):
            started=time_utc();proc=subprocess.Popen([exe,build/'graph.bin',w,out],env=env)
            rc=proc.wait();receipt['workers'][w]=dict(pid=proc.pid,start_utc=started,end_utc=time_utc(),exit=rc)
            (out/'environment.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
            if rc: raise SystemExit(rc)
if __name__=='__main__': main()
