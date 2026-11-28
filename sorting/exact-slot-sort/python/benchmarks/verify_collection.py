"""Replay all standalone proofs and audit the reported primary data.

Requires Python >=3.10, git and Lean 4.36.0 via elan. Invoke anywhere in a
checkout. Local benchmark outputs and toolchain caches are ignored.
"""
from pathlib import Path
import argparse
import csv
import subprocess

ROOT=Path(__file__).resolve().parents[4]
def audit(proofs):
    tracked=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0')
    tracked={Path(f) for f in tracked if f}
    assert {p.parts[0] for p in tracked}=={'sorting','intervals'}
    sort_names={'exact-slot-sort','one-spill-sort','twin-bucket-sort','any-spacing-pair-sort','mean-width-pair-sort'}
    expected={'sorting':sort_names,'intervals':{'phase-window-counter'}}
    for category,names in expected.items():
        assert names.issubset({p.parts[1] for p in tracked if p.parts[0]==category})
        for name in names:
            prefix=Path(category,name)
            files=[p for p in tracked if p.parent==prefix]
            assert sorted(p.suffix for p in files)==['.lean','.md','.pdf'],prefix
            assert prefix/'README.md' in files
            leaf=next(p for p in files if p.suffix=='.lean')
            if proofs:subprocess.run(['lean','+leanprover/lean4:v4.36.0','-DwarningAsError=true',str(leaf)],cwd=ROOT,check=True)
    methods={'dyadic-strict','dyadic-one-spill','dyadic-pair-buckets','spacing-pair-sort','mean-width-pair-sort'}
    master=None
    for lang in ('cpp','java','rust','python','ruby'):
        file=ROOT/'sorting/exact-slot-sort'/lang/'benchmarks/timings.csv'
        with file.open() as fh: rows=list(csv.DictReader(fh))
        table={(r['family'],int(r['n']),int(r['rep']),r['method']):r['route'] for r in rows if r['method'] in methods}
        assert len(table)==1100 and (master is None or master==table),lang
        master=table
    master=None
    for lang in ('java','rust','python','ruby'):
        file=ROOT/'intervals/phase-window-counter'/lang/'timings.csv'
        table={}
        with file.open() as fh:
            for r in csv.DictReader(fh):
                key=r['family'],int(r['n']),int(r['rep'])
                result=int(r['result'])
                assert key not in table or table[key]==result
                table[key]=result
        assert len(table)==96 and (master is None or master==table),lang
        master=table
    print('Primary CSVs agree on 1,100 sorting decisions per language and 96 interval answers per language.')
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--proofs',action='store_true');audit(parser.parse_args().proofs)
