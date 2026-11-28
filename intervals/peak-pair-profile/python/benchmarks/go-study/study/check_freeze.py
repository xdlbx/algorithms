"""Check the frozen Go plan, benchmark and public package at their repository paths."""
from pathlib import Path
import hashlib
here=Path(__file__).resolve().parent
leaf=here.parents[3]
for line in (here/'FROZEN.sha256').read_text().splitlines():
    digest,name=line.split('  ',1)
    source=(leaf/'go'/Path(name).name) if name.startswith('../go/') else (here/name)
    if hashlib.sha256(source.read_bytes()).hexdigest()!=digest:raise ValueError(str(source))
print('Verified all nine frozen Go study inputs.')
