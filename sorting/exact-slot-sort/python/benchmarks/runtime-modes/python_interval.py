"""Load verified extensions, then run the same interval benchmark and controls."""

import importlib
import runpy
from pathlib import Path
import sys

repo, compiled, fixtures, output = sys.argv[1:]
if compiled != "-":
    sys.path.insert(0, compiled)
    for name in ("phase_window_counter", "anchor_mask_counter"):
        m = importlib.import_module(name)
        assert Path(m.__file__).suffix in (".so", ".pyd"), m.__file__
bench = Path(repo) / "intervals/anchor-mask-counter/python/benchmarks/benchmark.py"
sys.path.insert(0, str(bench.parent))
sys.argv = [str(bench), fixtures, output]
runpy.run_path(str(bench), run_name="__main__")
