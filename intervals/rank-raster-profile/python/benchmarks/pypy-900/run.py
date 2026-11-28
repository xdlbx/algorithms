"""Time complete ordinary-list calls in twelve serialized, fresh processes."""
from time import perf_counter_ns

ENTRY_NS = perf_counter_ns()

import argparse
import csv
import fcntl
import gzip
import hashlib
import io
import json
import os
from array import array
from contextlib import ExitStack
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

from design import (CANDIDATE, HERE, MAX_CALLS, MIN_CALLS, MODES, MONTH, TARGET_NS,
                    WORKERS, cases, schedule, scopes, shuffled)


def load_ticks(path, expected_hash):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_hash:
        raise ValueError(f"Unrecognized input {path.name}")
    words = array("Q")
    words.frombytes(raw)
    if sys.byteorder != "little":
        words.byteswap()
    ticks = words.tolist()
    if len(ticks) != 32_768 or any(a > b for a, b in zip(ticks, ticks[1:])):
        raise ValueError(f"Wrong size or order in {path.name}")
    return ticks


def unpack_profile(encoded):
    return [tuple(map(int, pair.split(":"))) for pair in encoded.split("|")]


def validate_vm(mode):
    if mode == "cpython":
        if sys.implementation.name != "cpython":
            raise ValueError("Expected CPython")
        return
    if sys.implementation.name != "pypy":
        raise ValueError("Expected PyPy")
    interpreter_options = sys.orig_argv[1:sys.orig_argv.index(__file__)]
    expected = ["--jit", "off"] if mode == "pypy-nojit" else []
    if interpreter_options != expected:
        raise ValueError(f"Unexpected interpreter options: {interpreter_options}")


def timed_batch(function, ticks, expected):
    elapsed = calls = 0
    while calls < MIN_CALLS or (elapsed < TARGET_NS and calls < MAX_CALLS):
        start = perf_counter_ns()
        actual = function(ticks, 900)
        duration = perf_counter_ns() - start
        if duration <= 0 or actual != expected:
            raise ValueError("Invalid duration or incorrect full profile")
        elapsed += duration
        calls += 1
        del actual
    return elapsed, calls


def worker(args):
    validate_vm(args.mode)
    from controls import panel

    funcs = panel(args.library, args.mode == "cpython")
    if set(funcs) != {CANDIDATE, *scopes(args.mode)["all"]}:
        raise ValueError(f"Unexpected method inventory: {sorted(funcs)}")
    versions = {"runtime": " ".join(sys.version.split()), "machine": platform.machine(),
                "system": platform.system(), "macos": platform.mac_ver()[0]}
    if args.mode == "cpython":
        import numpy
        versions["numpy"] = numpy.__version__
    else:
        versions["numpy"] = None
    ready_ns = perf_counter_ns()
    traces = []
    if args.mode.startswith("pypy"):
        import pypyjit
        pypyjit.set_compile_hook(lambda info: traces.append(info.type), operations=False)
    for count, repeats in ((768, 6), (4096, 2), (32_768, 1)):
        sample = [(i * 3) // 8 + i // 123 for i in range(count)]
        expected = funcs["pure-histogram"](sample, 900)
        for function in funcs.values():
            for _ in range(repeats):
                if function(sample, 900) != expected:
                    raise ValueError("Synthetic warmup disagrees")
    if args.mode.startswith("pypy"):
        pypyjit.set_compile_hook(None)
        if bool(traces) != (args.mode == "pypy-jit"):
            raise ValueError("JIT trace observations disagree with launch mode")
    warm_ns = perf_counter_ns()
    rows = cases(args.fixtures, args.stage)
    ticks = {day: load_ticks(args.fixtures / row["path"], row["sha256"]) for day, row in rows.items()}
    expected = {day: unpack_profile(row["profile"]) for day, row in rows.items()}
    for day, ans in expected.items():
        if sum(mass for _, mass in ans) != 900:
            raise ValueError(f"Phase mass for {day}")
    fixtures_ns = perf_counter_ns()
    header = ["mode", "worker", "stage", "position", "batch", "date", "method",
              "n", "width", "input_sha256", "calls", "elapsed_ns", "profile"]
    name = f"{args.mode}-{args.worker}-{args.stage}"
    with TemporaryDirectory(dir=args.out) as temporary:
        temp = Path(temporary)
        with ExitStack() as files:
            stream = files.enter_context((temp / "raw.gz").open("wb"))
            compressed = files.enter_context(gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0))
            lines = files.enter_context(io.TextIOWrapper(compressed, encoding="utf-8", newline=""))
            writer = csv.writer(lines, lineterminator="\n")
            writer.writerow(header)
            for position, (batch, day, method) in enumerate(schedule(args.mode, args.worker, args.stage)):
                elapsed, calls = timed_batch(funcs[method], ticks[day], expected[day])
                row = rows[day]
                writer.writerow([args.mode, args.worker, args.stage, position, batch, day, method,
                                 len(ticks[day]), 900, row["sha256"], calls, elapsed, row["profile"]])
        receipt = dict(versions, mode=args.mode, worker=args.worker, stage=args.stage,
                       timer="perf_counter_ns", startup_ns=ENTRY_NS-args.launched,
                       imports_and_library_ns=ready_ns-ENTRY_NS, synthetic_warmup_ns=warm_ns-ready_ns,
                       input_setup_ns=fixtures_ns-warm_ns, warmup_jit_traces=len(traces),
                       library_sha256=hashlib.sha256(args.library.read_bytes()).hexdigest())
        (temp / "receipt").write_text(json.dumps(receipt, indent=2) + "\n")
        (temp / "raw.gz").replace(args.out / f"{name}.csv.gz")
        (temp / "receipt").replace(args.out / f"{name}.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, required=True)
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--pypy", type=Path)
    parser.add_argument("--cpython", type=Path)
    parser.add_argument("--lock", type=Path)
    parser.add_argument("--mode", choices=MODES)
    parser.add_argument("--worker", choices=WORKERS)
    parser.add_argument("--stage", choices=MONTH)
    parser.add_argument("--launched", type=int)
    args = parser.parse_args()
    if args.mode:
        worker(args)
        return
    if not (args.pypy and args.cpython and args.lock):
        parser.error("provide both runtime paths and a common timing lock")
    for name in ("manifest.csv", "answers.csv"):
        if (args.fixtures / name).read_bytes() != (HERE / "fixtures" / name).read_bytes():
            raise ValueError(f"Input table differs from the pinned fixture: {name}")
    args.out.mkdir(exist_ok=True, parents=True)
    if any(args.out.glob("*.csv.gz")) or any(args.out.glob("*.json")):
        parser.error("use a new output directory for a complete replay")
    environment = os.environ.copy()
    for name in ("PYTHONPATH", "PYTHONHOME", "RANK_STUDY_EXT", "RANK_STUDY_REPO", "PYPYLOG", "PYPYJIT"):
        environment.pop(name, None)
    environment.update(PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0", OPENBLAS_NUM_THREADS="1",
                       VECLIB_MAXIMUM_THREADS="1", OMP_NUM_THREADS="1")
    with args.lock.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for stage in MONTH:
            for repetition in WORKERS:
                for mode in shuffled(MODES, f"launch/{stage}/{repetition}"):
                    cmd = [str(args.cpython if mode == "cpython" else args.pypy)]
                    if mode == "pypy-nojit":
                        cmd += ["--jit", "off"]
                    cmd += [str(HERE / "run.py"), "--fixtures", str(args.fixtures.resolve()),
                            "--library", str(args.library.resolve()), "--out", str(args.out.resolve()),
                            "--mode", mode, "--worker", repetition, "--stage", stage]
                    subprocess.run([*cmd, "--launched", str(perf_counter_ns())], env=environment, check=True)
                    print(mode, repetition, stage, flush=True)


if __name__ == "__main__":
    main()
