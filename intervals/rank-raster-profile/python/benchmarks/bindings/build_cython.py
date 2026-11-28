"""Build the candidate and each pure Python control as extensions, preserving Python ints."""
import os
from pathlib import Path
import shutil
import sys
from setuptools import Extension,setup
from Cython.Build import cythonize
here=Path(__file__).resolve().parent
path=Path(sys.argv[1]).resolve()
path.mkdir(parents=True,exist_ok=True)
other=here.parents[3]/'peak-pair-profile/python'
sources=[here/'controls.py',here.parents[1]/'rank_raster_profile.py',other/'peak_pair_profile.py',other/'benchmarks/folded_scan.py']
for s in sources:shutil.copyfile(s,path/s.name)
os.chdir(path)
setup(name='rank-binding-study',script_args=['build_ext','--inplace'],ext_modules=cythonize(
      [Extension(s.stem,[s.name]) for s in sources],
      compiler_directives={'language_level':3,'infer_types':False,'annotation_typing':False}))
