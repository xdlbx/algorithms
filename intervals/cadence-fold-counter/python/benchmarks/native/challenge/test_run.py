import argparse,csv,os,random,shutil,subprocess,sys
from pathlib import Path
from collections import defaultdict
C=Path(__file__).resolve().parent;N=C.parent;sys.path.insert(0,str(N))
from prepare import HERE,JAVA,REPO,METHODS
ap=argparse.ArgumentParser();ap.add_argument('fixtures',type=Path);ap.add_argument('out',type=Path);args=ap.parse_args();build=C/'build';build.mkdir(exist_ok=True)
orig=N/'build';ja=(orig/'AnchorBench.java').read_text().replace('Map.ofEntries(','Map.ofEntries(Map.entry("uniform-progression",Challenge::progression),Map.entry("drawdown-proof",Challenge::drawdown),')
(build/'AnchorBench.java').write_text(ja)
subprocess.run([JAVA/'bin/javac','-cp',orig/'classes','-d',build,C/'Challenge.java',build/'AnchorBench.java'],check=True)
cp=f'{build}:{orig/"classes"}'
cppmap='''#include "challengers.hpp"
const std::map<std::string,Counter> panel=[]{
    auto p=methods;p["uniform-progression"]=progression;p["drawdown-proof"]=drawdown;return p;
}();'''
for stem in ('verify','bench'):
    s=(N/(stem+'.cpp')).read_text().replace('#include "controls.hpp"',cppmap).replace('fn]:methods','fn]:panel').replace('methods.at(name)','panel.at(name)')
    if stem=='verify':s=s.replace('{fold,peaks,paired_probe,nofold,word,','{fold,peaks,paired_probe,nofold,word,progression,drawdown,')
    (build/(stem+'.cpp')).write_text(s)
    subprocess.run(['clang++','-std=c++20','-O3','-march=native','-I',N,'-I',C,build/(stem+'.cpp'),'-o',build/stem],check=True)
subprocess.run([build/'verify'],check=True);subprocess.run([JAVA/'bin/java','-Xmx384m','-cp',cp,'Verify'],check=True)
lock=REPO/'sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py'
args.out.mkdir(parents=True,exist_ok=True)
sources={arm:(args.fixtures/arm).resolve() for arm in ('discovery','confirmation')};sources['warm']=(N/'fixtures/warm').resolve()
for arm,source in sources.items():
    dest=args.out/'schedules'/arm;dest.mkdir(exist_ok=True,parents=True);rows=list(csv.DictReader((source/'schedule.csv').open()))
    for r in rows:
        p=dest/r['path']
        if not p.exists():os.link(source/r['path'],p)
        pool=METHODS+['uniform-progression','drawdown-proof']
        random.Random(f"cadence/extra/016c9/{arm}/{r['family']}/{r['n']}/{r['rep']}").shuffle(pool);r['methods']='|'.join(pool)
    fields=rows[0].keys()
    with (dest/'schedule.csv').open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');wr.writeheader();wr.writerows(rows)
for lang in ('cpp','java'):
    for arm in ('discovery','confirmation'):
        f=args.out/'schedules'/arm;out=args.out/f'{lang}-{arm}.csv'
        cmd=[build/'bench',f,out] if lang=='cpp' else [JAVA/'bin/java','-Xms384m','-Xmx384m','-cp',cp,'WarmService',args.out/'schedules/warm',f,out]
        subprocess.run([sys.executable,lock,*cmd],check=True)
