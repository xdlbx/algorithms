"""Recreate the historical C++/Java studies and the guarded C++ package study."""
import argparse
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = next(p for p in HERE.parents if (p / "intervals/peak-pair-profile/cpp/peak_pair_profile.hpp").is_file())


def check_hash(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Source or data has drifted from its measured version: {path}")


def historical_checkout(out, metadata):
    root = out / "historical-source"
    peak = root / "intervals/peak-pair-profile"
    peak.parent.mkdir(parents=True, exist_ok=True)
    if not peak.exists():
        peak.symlink_to(REPO / "intervals/peak-pair-profile", target_is_directory=True)
    sources = json.loads((HERE / "qualification.json").read_text())["official_sources"]
    for name, digest in sources.items():
        src = REPO / name
        if name == metadata["source"]:
            src = HERE / "packaged-reattest" / metadata["historical_source"]
        check_hash(src, digest)
        dest = root / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
    return root


def make_warm_schedule(out):
    src = REPO / "intervals/peak-pair-profile/python/benchmarks/native/study.py"
    spec = importlib.util.spec_from_file_location("peak_warm_shapes", src)
    peak = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(peak)
    warm = out / "warm"
    warm.mkdir(exist_ok=True)
    with (HERE / "results/schedules/A-warm.csv").open() as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        n, width = int(row["n"]), int(row["w"])
        family = row["family"]
        path = warm / row.pop("input_file")
        keys = peak.synthetic(family, n, width, f"ppp/warm/019d/{n}/{width}/{family}")
        if peak.oracle(keys, width) != row["profile"] or any(a > b for a, b in zip(keys, keys[1:])):
            raise ValueError(f"Warmup corpus or oracle drifted: {path}")
        path.write_bytes(struct.pack(f"<{n}Q", *keys))
        row["path"] = str(path)
    schedule = warm / "schedule.csv"
    with schedule.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return schedule


def run(script, *args):
    subprocess.run([sys.executable, "-B", str(script), *map(str, args)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="directory outside the checkout for new results")
    parser.add_argument("--corpus", type=Path, default=HERE.parent / "corpus/fixtures")
    parser.add_argument("--lock", type=Path)
    parser.add_argument("--verify-only", action="store_true", help="run historical registry and current package correctness checks without timing")
    args = parser.parse_args()
    if not os.environ.get("JAVA_HOME"):
        raise SystemExit("Set JAVA_HOME to JDK 25 for the Vector API controls.")

    out = args.out.resolve()
    if out == REPO or REPO in out.parents:
        raise SystemExit("Choose a replay output directory outside the source checkout.")
    out.mkdir(parents=True, exist_ok=True)
    lock = (args.lock or out / "timing.lock").resolve()
    metadata = json.loads((HERE / "packaged-reattest/qualification.json").read_text())
    check_hash(REPO / metadata["source"], metadata["source_sha256"])
    pristine = historical_checkout(out, metadata)
    warm = make_warm_schedule(out)

    build = out / "build"
    primary = out / "results"
    expanded = out / "explicit-streams/results"
    checked = out / "packaged-reattest/results"
    run(HERE / "build.py", pristine, build)
    subprocess.run([build / "verify"], check=True)
    java = Path(os.environ["JAVA_HOME"]) / "bin/java"
    subprocess.run([java, "--add-modules", "jdk.incubator.vector", "-Xmx512m", "-cp", build, "Verify"], check=True)
    package_test = build / "guarded-package-test"
    package_source = (REPO / metadata["source"]).parent
    subprocess.run([os.environ.get("CXX", "c++"), "-std=c++20", "-O2",
                    package_source / "test.cpp", "-o", package_test], check=True)
    subprocess.run([package_test], check=True)
    if args.verify_only:
        return

    corpus = args.corpus.resolve()
    for filename in ("manifest", "answers"):
        check_hash(corpus / f"{filename}.csv", metadata["source_inputs"][f"{filename}_sha256"])
    # The historical direct writer is used exclusively on the frozen sorted fixtures.
    with (corpus / "manifest.csv").open() as f:
        rows = list(csv.DictReader(f))
    for filename, length, digest in {(r["path"], int(r["n"]), r["sha256"]) for r in rows}:
        path = corpus / filename
        check_hash(path, digest)
        keys = struct.unpack(f"<{length}Q", path.read_bytes())
        if any(a > b for a, b in zip(keys, keys[1:])):
            raise ValueError(f"Historical benchmark requires a sorted fixture: {path}")

    run(HERE / "run.py", "new", corpus, warm, build, primary, "--lock", lock)
    run(HERE / "summary.py", primary)
    run(HERE / "explicit-streams/study.py", pristine, build, primary / "schedules", expanded, "--lock", lock)
    run(HERE / "explicit-streams/summarize.py", expanded)
    extra_build = expanded.parent / "build"
    run(HERE / "packaged-reattest/run.py", REPO, extra_build, extra_build / "schedules", checked, "--lock", lock)
    run(HERE / "packaged-reattest/summarize.py", checked, primary, expanded)


if __name__ == "__main__":
    main()
