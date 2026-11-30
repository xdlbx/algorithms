"""Time three fresh CPython launches up to an imported and loaded native counter."""
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter_ns

root = Path(__file__).resolve().parents[1]
child = "from dictionary_count import _library; _library(); print('ready', flush=True)"
samples = []
for _ in range(3):
    begin = perf_counter_ns()
    with subprocess.Popen([sys.executable, "-c", child], cwd=root, stdout=subprocess.PIPE) as process:
        signal = process.stdout.readline()
        elapsed = perf_counter_ns() - begin
        if signal != b"ready\n" or process.wait() != 0:
            raise RuntimeError("startup probe failed")
    samples.append(elapsed)
print(json.dumps({"python": sys.version.split()[0], "launch_to_native_ready_ns": samples}, indent=2))
