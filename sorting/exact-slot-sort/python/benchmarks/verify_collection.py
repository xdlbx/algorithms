"""Replay all standalone proofs and audit the reported primary data.

Requires Python >=3.10, git and Lean 4.36.0 via elan. Invoke anywhere in a
checkout. Local benchmark outputs and toolchain caches are ignored.
"""
from pathlib import Path
import argparse
import csv
import json
import subprocess

ROOT=Path(__file__).resolve().parents[4]
def audit(proofs):
    tracked=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0')
    tracked={Path(f) for f in tracked if f}
    assert all(len(path.parts) >= 3 for path in tracked), 'Expected class/algorithm/file'
    leaves = {Path(*path.parts[:2]) for path in tracked}
    initial_sorts = ('exact-slot-sort','one-spill-sort','twin-bucket-sort',
                     'any-spacing-pair-sort','mean-width-pair-sort')
    assert all(Path('sorting', name) in leaves for name in initial_sorts)
    assert Path('intervals/phase-window-counter') in leaves
    for prefix in sorted(leaves):
        files = [path for path in tracked if path.parent == prefix]
        assert sorted(path.suffix for path in files) == ['.lean', '.md', '.pdf'], prefix
        assert prefix/'README.md' in files
        language_dirs = {p.parts[2] for p in tracked if len(p.parts)>3 and Path(*p.parts[:2])==prefix}
        manifest = json.loads((ROOT/prefix/'python/paper/eligibility.json').read_text())
        assert set(manifest['entries']) == language_dirs, prefix
        assert set(manifest['qualified']) == {k for k,v in manifest['entries'].items() if v['status']=='Qualified'}, prefix
        if proofs:
            proof = next(path for path in files if path.suffix == '.lean')
            subprocess.run(['lean','+leanprover/lean4:v4.36.0','-DwarningAsError=true',str(proof)],
                           cwd=ROOT,check=True)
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
