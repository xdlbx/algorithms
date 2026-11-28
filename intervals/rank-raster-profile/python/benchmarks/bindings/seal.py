"""Print repository-relative source SHA-256 digests for this panel."""
from hashlib import sha256
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[4]
rank=root/'intervals/rank-raster-profile'
old=root/'intervals/peak-pair-profile'
files=[here/name for name in ('PLAN.md','controls.py','worker.py','run.py','summarize.py','build_cython.py','test_controls.py','seal.py')]
files += [rank/'ruby/benchmarks'/f for f in ('controls.rb','worker.rb','test_controls.rb')]
files += [rank/f for f in ('python/rank_raster_profile.py','ruby/lib/rank_raster_profile.rb','cpp/native/rank_raster.cpp','cpp/native/rank_raster.h')]
files += [old/f for f in ('python/peak_pair_profile.py','ruby/lib/peak_pair_profile.rb','python/benchmarks/folded_scan.py','ruby/benchmarks/folded_scan.rb','ruby/benchmarks/controls.rb')]
for p in sorted(files):print(f'{sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root)}')
