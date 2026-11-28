"""Build all eight measured Python modules consistently using generic Python integer arithmetic."""
import os
from pathlib import Path
import shutil
import sys
from setuptools import Extension,setup
from Cython.Build import cythonize

HERE=Path(__file__).resolve().parent
root=HERE.parents[4]
out=Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
anchor=root/'intervals/anchor-mask-counter/python'
phase=root/'intervals/phase-window-counter/python'
sources=[HERE/'cadence_controls.py', HERE.parents[1]/'cadence_fold_counter.py',
         anchor/'anchor_mask_counter.py',anchor/'benchmarks/benchmark.py',anchor/'benchmarks/projected.py',
         phase/'baselines.py',phase/'phase_window_counter.py',phase/'benchmarks/public-workloads/controls/early.py']
for s in sources: shutil.copyfile(s,out/s.name)
os.chdir(out)
setup(name='cadence-local-study',script_args=['build_ext','--inplace'],ext_modules=cythonize(
      [Extension(s.stem,[s.name]) for s in sources],
      compiler_directives={'language_level':3,'infer_types':False,'annotation_typing':False}))
