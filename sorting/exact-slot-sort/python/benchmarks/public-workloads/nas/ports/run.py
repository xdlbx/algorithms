"""Replay exact NAS IS S/W keys through the existing PBBS language API adapters."""
from argparse import ArgumentParser
from collections import defaultdict
import csv
import hashlib
import os
from pathlib import Path
import subprocess
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
FIELDS = "language family n rep order method route elapsed_ns verified".split()


def prepare(captures, scratch):
    def read(row):
        data = (captures / row["file"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise ValueError(row["file"])
        return np.frombuffer(data, dtype="<u4")
    records = list(csv.DictReader((HERE.parent / "results/manifest.csv").open()))
    probes = defaultdict(list)
    for row in csv.DictReader((HERE.parent / "results/expected-ranks.csv").open()):
        probes[row["class"], int(row["iteration"])].append(row)
    checked = []
    for cls in ("S", "W"):
        rows = [r for r in records if r["class"] == cls]
        official = read(next(r for r in rows if r["kind"] == "final-output"))
        for row in (r for r in rows if r["kind"] == "input"):
            iteration = int(row["iteration"])
            values = read(row)
            n = int(row["n"])
            assert len(values) == n and values.max() < n
            # Independent full-output oracle from multiplicities, then five NASA ranks.
            counts = np.bincount(values.astype(np.intp))
            expected = np.repeat(np.arange(len(counts), dtype="<u8"), counts)
            active = probes[cls, iteration]
            assert len(active) == 5
            for probe in active:
                index, key, rank = (int(probe[k]) for k in ("index","key","strict_rank"))
                assert values[index] == key and int(expected.searchsorted(key)) == rank
            if iteration == 10:
                assert np.array_equal(expected, official)
            name = f"IS-{cls}-{iteration:02d}"
            raw = values.astype("<u8")
            source, reference = scratch / (name + ".u64le"), scratch / (name + ".sorted.u64le")
            raw.tofile(source)
            expected.tofile(reference)
            checked.append(dict(family=name, n=n, iteration=iteration, input_sha256_u32=row["sha256"],
                                input_sha256_u64=hashlib.sha256(raw).hexdigest(),
                                sorted_sha256_u64=hashlib.sha256(expected).hexdigest(), probes=5,
                                official_full_output=int(iteration==10)))
    return checked


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("root", "pbbs", "captures", "scratch", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--languages",nargs="+",default=["java","rust","go","python","ruby"])
    args = parser.parse_args()
    args.scratch.mkdir(parents=True,exist_ok=True)
    args.output.mkdir(parents=True,exist_ok=True)
    checked = prepare(args.captures, args.scratch)
    with (args.output / "inputs.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=checked[0],lineterminator="\n");w.writeheader();w.writerows(checked)
    pbbs = args.pbbs.resolve()
    env = dict(os.environ, ALGORITHMS_ROOT=str(args.root.resolve()), GOMAXPROCS="1",
               OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", PARLAY_NUM_THREADS="1")
    commands = {
        "java":[env.get("JAVA","java"),"-Xms128m","-Xmx2g","-cp",pbbs/"bin/classes","JavaPorts"],
        "go":[pbbs/"bin/go"],"rust":[pbbs/"bin/rust"],
        "python":[env.get("PBBS_PYTHON",sys.executable),pbbs/"src/python_port.py"],
        "ruby":[env.get("RUBY","ruby"),pbbs/"src/ruby_port.rb"],
    }
    lock = args.root / "sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py"
    for lang in args.languages:
        with (args.output / (lang+".csv")).open("w") as out:
            print(",".join(FIELDS),file=out,flush=True)
            for row in sorted(checked,key=lambda r:(r["iteration"]!=10,r["iteration"],r["n"])):
                name=row["family"]
                src,ref = (args.scratch/(name+s) for s in (".u64le",".sorted.u64le"))
                reps=5 if row["iteration"]==10 else 0
                subprocess.run([sys.executable,lock,*commands[lang],src,ref,name,str(row["n"]),str(reps)],
                               check=True,env=env,stdout=out)
                out.flush()
        print(f"Verified {lang}",flush=True)


if __name__ == "__main__":
    main()
