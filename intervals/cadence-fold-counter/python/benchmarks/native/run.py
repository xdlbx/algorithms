import argparse,csv,hashlib,random,subprocess,sys
from pathlib import Path
from prepare import HERE, JAVA, METHODS, REPO
p=argparse.ArgumentParser();p.add_argument('--fixtures',type=Path,default=HERE/'fixtures');p.add_argument('--results',type=Path,default=HERE/'results')
p.add_argument('--warm',type=Path,default=HERE/'fixtures/warm');p.add_argument('--language',choices=['cpp','java','both'],default='both')
p.add_argument('--order-salt',default='');a=p.parse_args();a.results.mkdir(parents=True,exist_ok=True)
lock=REPO/'sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py'
for language in (['cpp','java'] if a.language=='both' else [a.language]):
    for arm in ['discovery','confirmation']:
        directory=a.fixtures/arm
        for row in csv.DictReader((directory/'schedule.csv').open()):
            assert hashlib.sha256((directory/row['path']).read_bytes()).hexdigest()==row['sha256']
            assert sorted(row['methods'].split('|'))==sorted(METHODS)
        out=a.results/f'{language}-{arm}.csv'
        if language=='cpp':cmd=[HERE/'build/bench',directory,out]
        else:cmd=[JAVA/'bin/java','-Xms384m','-Xmx384m','-cp',HERE/'build/classes','WarmService',a.warm,directory,out]
        subprocess.run([sys.executable,lock,*cmd],check=True)
