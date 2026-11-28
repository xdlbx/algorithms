"""Evaluate every fixed-stream challenger together with all earlier independent methods."""
import runpy,sys
from pathlib import Path
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here.parent))
import run
run.M=run.M+(here/'added.txt').read_text().split()
runpy.run_path(str(here.parent/'summary.py'),run_name='__main__')
