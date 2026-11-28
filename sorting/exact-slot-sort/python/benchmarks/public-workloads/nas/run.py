"""Verify fixture digests, build single-thread C++ comparators and run under the timing lock."""

import argparse
import csv
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
from prepare import HERE, sha


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--build", type=Path, required=True)
    p.add_argument("--results", type=Path, default=HERE / "results")
    p.add_argument(
        "--classes", nargs="+", choices=("S", "W", "A"), default=["S", "W", "A"]
    )
    p.add_argument("--blocks", type=int, default=3)
    a = p.parse_args()
    repo, build, results = a.repo.resolve(), a.build.resolve(), a.results.resolve()
    with (results / "manifest.csv").open() as f:
        selected = [r for r in csv.DictReader(f) if r["class"] in a.classes]
    if len(selected) != 11 * len(a.classes):
        raise ValueError("missing manifest rows")
    for r in selected:
        fn = build / "capture" / r["file"]
        if sha(fn) != r["sha256"] or fn.stat().st_size != 4 * int(r["n"]):
            raise ValueError(fn)
    shared = repo / "sorting/exact-slot-sort/cpp/benchmarks"
    archive = shared / "vq/highway-1.4.0.tar.gz"
    if (
        sha(archive)
        != "36f672ab48ddb3c8555e9e89e16fe400cd7d16c6eb455a1a3d0c146a63ababdc"
    ):
        raise ValueError(archive)
    with tarfile.open(archive, "r:gz") as t:
        t.extractall(build)
    subprocess.run(
        ["sh", shared / "vq/build.sh", build / "highway-1.4.0", build / "vq"],
        check=True,
    )
    cpu = (
        "-mcpu=native"
        if platform.machine() in ("arm64", "aarch64")
        else "-march=native"
    )
    cxx = os.environ.get("CXX", "clang++")
    subprocess.run(
        [
            cxx,
            "-std=c++20",
            "-O3",
            "-DNDEBUG",
            cpu,
            "-D_LIBCPP_ENABLE_CXX20_REMOVED_TYPE_TRAITS",
            "-I",
            repo,
            HERE / "replay.cpp",
            build / "vq/libexternal_vq.a",
            "-o",
            build / "replay",
        ],
        check=True,
    )
    lock = repo / "sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py"
    subprocess.run(
        [
            sys.executable,
            lock,
            build / "replay",
            build / "capture",
            results / "expected-ranks.csv",
            str(a.blocks),
            results / "timings.csv",
            *a.classes,
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
