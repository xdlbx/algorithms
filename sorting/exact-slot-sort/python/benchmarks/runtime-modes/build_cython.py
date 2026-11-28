"""Compile the unchanged Python public algorithms with ordinary Python integer semantics."""

import sys
from pathlib import Path
from shutil import copyfile
from setuptools import Extension, setup
from Cython.Build import cythonize
import os

repo, build = map(Path, sys.argv[1:])
repo = repo.resolve()
build.mkdir(parents=True, exist_ok=True)
os.chdir(build)
exts = []
for proof in sorted(repo.glob("*/*/*.lean")):
    leaf = proof.parent
    name = leaf.name.replace("-", "_")
    src = leaf / "python" / (name + ".py")
    copyfile(src, name + ".py")
    exts.append(Extension(name, [name + ".py"]))
setup(
    name="runtime-benchmark-extensions",
    ext_modules=cythonize(
        exts,
        compiler_directives={
            "language_level": 3,
            "annotation_typing": False,
            "infer_types": False,
        },
    ),
    script_args=["build_ext", "--inplace"],
)
