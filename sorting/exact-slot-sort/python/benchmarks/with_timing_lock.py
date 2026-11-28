"""Serialize timed processes sharing this host. Usage: python3 with_timing_lock.py command args..."""
import fcntl
import os
from pathlib import Path
import subprocess
import sys
import tempfile

with (Path(tempfile.gettempdir()) / f"algorithms-research-timing-{os.getuid()}.lock").open("a") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    sys.exit(subprocess.run(sys.argv[1:]).returncode)
