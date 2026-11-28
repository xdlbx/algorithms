"""Replay the workspace boundary check on the original public Rust release and a temporary mutant."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
TAG = "rank-raster-profile-rust-v0.1.0"
SOURCE = "intervals/rank-raster-profile/rust/src/"


def run(rustc, temp, source, name):
    lib = temp / name
    lib.mkdir()
    (lib / "lib.rs").write_bytes(source)
    (lib / "fallback.rs").write_bytes(subprocess.check_output(["git", "show", f"{TAG}:{SOURCE}fallback.rs"], cwd=ROOT))
    crate = lib / "librank_raster_profile.rlib"
    subprocess.run([rustc, "--edition=2021", "--crate-name", "rank_raster_profile", "--crate-type=rlib",
                    "-O", lib / "lib.rs", "-o", crate], check=True)
    app = lib / ("check.exe" if os.name == "nt" else "check")
    subprocess.run([rustc, "--edition=2021", "-O", HERE / "oracle.rs", "--extern",
                    f"rank_raster_profile={crate}", "-o", app], check=True)
    return subprocess.run([app], capture_output=True, text=True)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--rustc", default="rustc")
    rustc = args.parse_args().rustc
    original = subprocess.check_output(["git", "show", f"{TAG}:{SOURCE}lib.rs"], cwd=ROOT)
    if original.count(b"span.checked_add(2)?") != 1:
        raise ValueError("Published layout formula changed")
    mutated = original.replace(b"span.checked_add(2)?", b"span.checked_add(1)?")
    with tempfile.TemporaryDirectory() as t:
        work = Path(t)
        correct = run(rustc, work, original, "published")
        if correct.returncode or not correct.stdout.startswith("7128 complete profiles matched"):
            raise ValueError(correct.stdout + correct.stderr)
        wrong = run(rustc, work, mutated, "mutant")
        if wrong.returncode != 1 or not wrong.stderr.startswith("layout mismatch"):
            raise ValueError("Expected a numerical counterexample from the reduced allocation: " + wrong.stderr)
        print(correct.stdout.strip())
        print("Rejected one-cell-short layout:", wrong.stderr.strip())


if __name__ == "__main__":
    main()
