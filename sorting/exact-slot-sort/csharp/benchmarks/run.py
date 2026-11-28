"""Run serialized .NET processes on the frozen fixture plan and retain replayable receipts."""
import argparse
import csv
import fcntl
import gzip
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
import time
import zipfile
from contextlib import contextmanager
from pathlib import Path

from design import HERE, MODES, WORKERS, fixtures, job_files, rows

PACKAGE_DLL = "Algorithms.Sorting.ExactSlotSort.dll"
VERSIONS = {"jit10": "10.0.15", "jit11": "11.0.0", "aot10": "10.0.15"}
FIELDS = "mode worker id records sha256 generator_crc valsort_crc exit status".split()


def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


@contextmanager
def timing_lock():
    name = Path(tempfile.gettempdir()) / f"algorithms-research-timing-{os.getuid()}.lock"
    with name.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def identity(args):
    dll = args.assembly.with_name(PACKAGE_DLL)
    with zipfile.ZipFile(args.package) as pkg:
        packed = hashlib.sha256(pkg.read("lib/net10.0/" + PACKAGE_DLL)).hexdigest()
    if sha(dll) != packed:
        raise ValueError("The installed benchmark library differs from the IL inside the selected NuGet package")
    paths = {p: getattr(args, p) for p in ("dotnet10", "dotnet11", "assembly", "aot", "library", "package", "valsort")}
    return {
        "sha256": {**{p: sha(file) for p, file in paths.items()}, "package_il": packed,
                   "jit_runtimeconfig": sha(args.assembly.with_suffix(".runtimeconfig.json")),
                   "jit_deps": sha(args.assembly.with_suffix(".deps.json"))},
        "versions": VERSIONS, "os": platform.platform(), "machine": platform.machine(),
        "workers": "fresh processes, A then B in reversed runtime order; benchmark processes serialized",
        "environment": {"DOTNET_TieredCompilation": "1", "DOTNET_TieredPGO": "1", "PARLAY_NUM_THREADS": "1"},
    }


def record_verdicts(args, output, mode, worker):
    result = []
    for known in rows("record-checks.csv"):
        fid = known["id"]
        file = output / (fid + ".sorted")
        digest = sha(file)
        if digest != fixtures()[fid]["expected_sha256"]:
            raise ValueError(f"Candidate output digest mismatch for {fid}")
        proc = subprocess.run([args.valsort, file], capture_output=True, text=True, check=True)
        log = proc.stdout + proc.stderr
        crc = re.search(r"^Checksum:\s*([0-9a-fA-F]+)\s*$", log, re.M)
        n = re.search(r"^Records:\s*(\d+)\s*$", log, re.M)
        if (not crc or not n or crc[1].lower() != known["generator_crc"] or n[1] != known["records"]
                or "SUCCESS - all records are in order" not in log):
            raise ValueError(f"Upstream validator disagrees for {fid}")
        result.append(dict(zip(FIELDS, [mode, worker, fid, n[1], digest, known["generator_crc"], crc[1].lower(), 0, "verified"])))
        file.unlink()
    return result


def process(args, run_dir, mode, worker):
    task = "correctness" if worker == "check" else "timing"
    dest = run_dir / f"{mode}-{worker}"
    dest.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        job = Path(tmp)
        content = job_files(mode, worker, task)
        for name, data in content.items():
            (job / name).write_bytes(data)
        (dest / "schedule.sha256").write_text("".join(f"{sha(job/name)}  {name}\n" for name in sorted(content)))
        if mode == "aot10":
            cmd = [args.aot]
        else:
            host = args.dotnet10 if mode == "jit10" else args.dotnet11
            cmd = [host, "--fx-version", VERSIONS[mode], args.assembly]
        env = dict(os.environ, DOTNET_TieredCompilation="1", DOTNET_TieredPGO="1", PARLAY_NUM_THREADS="1",
                   DOTNET_CLI_TELEMETRY_OPTOUT="1", CSHARP_SORT_NATIVE=str(args.library))
        cmd.extend([job, args.fixtures, mode, worker, str(time.time_ns() // 1_000_000), task, dest])
        subprocess.run(cmd, check=True, env=env)
    facts = dict(line.split("\t", 1) for line in (dest / "runtime.tsv").read_text().splitlines())
    if facts["version"] != VERSIONS[mode] or facts["dynamic_code"] != str(mode != "aot10"):
        raise ValueError(f"Different runtime than requested in {mode}/{worker}: {facts}")
    source = dest / "observations.csv"
    with source.open("rb") as data, (dest / "observations.csv.gz").open("xb") as saved:
        with gzip.GzipFile(filename="", mode="wb", mtime=0, fileobj=saved) as archive:
            shutil.copyfileobj(data, archive)
    source.unlink()
    result = record_verdicts(args, dest, mode, worker) if task == "timing" else []
    print(f"Verified {mode}/{worker} ({task})", flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("fixtures", "dotnet10", "dotnet11", "assembly", "aot", "library", "package", "valsort", "out"):
        parser.add_argument("--" + key, type=lambda s: Path(s).resolve(), required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose a new output directory")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    for name in ("manifest.csv", "records.csv", "nas-ranks.csv", "record-checks.csv"):
        if sha(HERE / "fixtures" / name) != sha(args.fixtures / name):
            raise ValueError(f"Fixture metadata differs from the fixed plan: {name}")
    facts = identity(args)
    # Retain completed receipts if a later worker encounters a system failure.
    run_dir = Path(tempfile.mkdtemp(prefix=args.out.name + ".partial-", dir=args.out.parent))
    print(f"Working directory: {run_dir}", flush=True)
    (run_dir / "build.json").write_text(json.dumps(facts, indent=2, sort_keys=True) + "\n")
    with timing_lock():
        for mode in MODES:
            process(args, run_dir, mode, "check")
        with (run_dir / "valsort.csv").open("x", newline="") as stream:
            table = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
            table.writeheader()
            for worker, modes in zip(WORKERS, (MODES, reversed(MODES))):
                for mode in modes:
                    table.writerows(process(args, run_dir, mode, worker))
                    stream.flush()
    run_dir.rename(args.out)


if __name__ == "__main__":
    main()
