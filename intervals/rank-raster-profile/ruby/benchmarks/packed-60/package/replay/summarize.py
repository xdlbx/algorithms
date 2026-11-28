"""Validate the primary worker rows once and report the installed public endpoints."""
import argparse
import csv
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1]
sys.path.insert(0, str(STUDY))
import analyze
from design import read, write


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("raw", type=Path)
    cli.add_argument("table", type=Path)
    cli.add_argument("--installation", type=Path, default=HERE / "installation.json")
    cli.add_argument("--fixtures", type=Path, default=STUDY / "fixtures")
    args = cli.parse_args()
    pins = json.loads(args.installation.read_text())["sha256"]
    analyze.MODES = {"yjit": analyze.MODES["yjit"]}
    with tempfile.TemporaryDirectory() as tmp:
        result = Path(tmp)
        analyze.analyze(args.raw, args.fixtures, result)
        processes = read(result / "processes.csv")
        if len({r["pid"] for r in processes}) != 4:
            raise ValueError("four distinct operating system workers required")
        for r in processes:
            if (r["library_sha256"], r["extension_sha256"], r["source_gem_sha256"], r["fallback_sha256"]) != (
                    pins["native_object"], pins["native_object"], pins["source_gem"], pins["installed_fallback"]):
                raise ValueError("worker used an unexpected installed gem, object or fallback")
        summary = [r for r in read(result / "summary.csv") if r["endpoint"] in
                   ("extension-independent", "fiddle-independent", "extension-all")]
        write(args.table, summary)
        print("Verified", sum(int(r["verified_calls"]) for r in processes), "public calls in",
              sum(int(r["batches"]) for r in processes), "batches across four YJIT processes.")


if __name__ == "__main__":
    main()
