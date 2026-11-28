"""Launch three Ruby modes serially and keep timing receipts beside each complete run."""
import argparse
import fcntl
import gzip
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import time

from design import (HERE, MAX_CALLS, METHODS, MIN_CALLS, MODES, STAGES, TARGET_NS,
                    WORKERS, fixtures, schedule, shuffled)


def run(ruby, library, extension, inputs, out):
    out.mkdir(parents=True, exist_ok=True)
    with (out.parent / "ruby-packed-60.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if any(out.iterdir()):
            raise ValueError("Use a fresh output directory")
        env = {k: v for k, v in os.environ.items() if not k.startswith(("RUBY_YJIT", "RUBY_ZJIT")) and k != "RUBYOPT"}
        env["RANK_RUBY_EXTENSION"] = str(extension)
        host = dict(os=platform.system(), system_version=platform.mac_ver()[0] or platform.release(), machine=platform.machine())
        if host["os"] == "Darwin":
            host["cpu"] = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
        for worker in WORKERS:
            for stage in STAGES:
                cases = fixtures(inputs, stage)
                for mode in shuffled(MODES, f"process/{worker}/{stage}"):
                    name = f"{mode}-{worker}-{stage}"
                    with tempfile.TemporaryDirectory(dir=out) as scratch:
                        tmp = Path(scratch)
                        job = dict(mode=mode, stage=stage, worker=worker, cases=cases, host=host,
                                   methods=METHODS, min_calls=MIN_CALLS, max_calls=MAX_CALLS, target_ns=TARGET_NS,
                                   schedule=list(schedule(mode, worker, stage)), fixtures=str(inputs), library=str(library))
                        (tmp / "job.json").write_text(json.dumps(job))
                        cmd = [str(ruby), *MODES[mode], str(HERE / "worker.rb"), str(tmp), str(time.time_ns())]
                        subprocess.run(cmd, env=env, check=True)
                        with (tmp / "raw.csv").open("rb") as raw, (tmp / "measured.gz").open("wb") as target:
                            with gzip.GzipFile(filename="", fileobj=target, mode="wb", mtime=0) as packed:
                                shutil.copyfileobj(raw, packed)
                        (tmp / "measured.gz").replace(out / (name + ".csv.gz"))
                        (tmp / "receipt.json").replace(out / (name + ".json"))
                    print(name, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("ruby", "library", "extension", "fixtures", "out"):
        parser.add_argument("--" + field, type=Path, required=True)
    args = parser.parse_args()
    run(*(value.resolve() for value in (args.ruby, args.library, args.extension, args.fixtures, args.out)))
