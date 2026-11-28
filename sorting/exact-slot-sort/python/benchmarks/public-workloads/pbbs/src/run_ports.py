"""Run one requested language under the shared timing lock on every fixture."""
import csv
import os
from pathlib import Path
import subprocess
import sys
D=Path(__file__).resolve().parents[1];R=Path(os.environ['ALGORITHMS_ROOT']).resolve()
lang=sys.argv[1]
cmd={'cpp':[D/'bin/cpp'],'java':[os.getenv('JAVA','java'),'-Xms128m','-Xmx2g','-cp',D/'bin/classes','JavaPorts'],
     'rust':[D/'bin/rust'],'go':[D/'bin/go'],'python':[os.getenv('PBBS_PYTHON',sys.executable),D/'src/python_port.py'],
     'ruby':[os.getenv('RUBY','ruby'),D/'src/ruby_port.rb'],
     'swift':[D/'bin/swift'],'javascript':[os.getenv('NODE','node'),D/'src/js_port.mjs']}[lang]
lock=R/'sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py'
with (D/'results'/f'{lang}.csv').open('w') as out:
    print('language,family,n,rep,order,method,route,elapsed_ns,verified',file=out,flush=True)
    for n in (10**6,10**7):
        for family in ('randomSeq','exptSeq'):
            stem=f'{family}-{n}';src=D/'data'/(stem+'.u64le');ref=D/'data'/(stem+'.sorted.u64le')
            reps=5 if n==10**6 or lang=='cpp' else 0
            subprocess.run([sys.executable,lock,*cmd,src,ref,family,str(n),str(reps)],check=True,stdout=out,
                env=dict(os.environ,PARLAY_NUM_THREADS='1',GOMAXPROCS='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1'))
            out.flush()
