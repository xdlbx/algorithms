"""Validate the original signed-off relative paths in the relocatable repository."""
import hashlib
from pathlib import Path

here=Path(__file__).resolve().parents[1]
leaf=here.parents[2]
for line in (here/"RUST-FROZEN.sha256").read_text().splitlines():
    digest, name = line.split("  ",1)
    if name.startswith("rust/"):
        target=here/"frozen-source"/name
    elif name.startswith("study/"):
        target=here/name
    elif name=="../peak-pair/rust-work/rust/src/lib.rs":
        target=leaf.parent/"peak-pair-profile/rust/src/lib.rs"
    else:
        raise ValueError(name)
    assert hashlib.sha256(target.read_bytes()).hexdigest()==digest, str(target)
print("Verified all nine frozen compiler, study and plan inputs.")
