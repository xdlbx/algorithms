"""Rebuild three external reference workloads and eight synthetic uint64 fixtures."""
import argparse
from pathlib import Path

from common import HERE, LEAF, rows, sha, table
import nas
import pbbs
import records
import synthetic

KEY_FIELDS = "id suite stage n input expected input_sha256 expected_sha256 purpose expected_route"
METADATA = ("manifest.csv", "records.csv", "pbbs-checks.csv", "nas-captures.csv", "nas-ranks.csv",
            "nas-checks.csv", "record-checks.csv")


def verify(output):
    for name in METADATA:
        if rows(output / name) != rows(HERE / name):
            raise ValueError(f"regenerated {name} differs from the published evidence")
    for name, bytes_per_item, count in (("manifest.csv", 8, 18), ("records.csv", 100, 4)):
        items = rows(HERE / name)
        if len(items) != count or len({r["id"] for r in items}) != count:
            raise ValueError(f"unexpected fixture count in {name}")
        for r in items:
            for field in ("input", "expected"):
                path = output / r[field]
                if path.stat().st_size != bytes_per_item * int(r["n"]) or sha(path) != r[field + "_sha256"]:
                    raise ValueError(f"invalid {r['id']} {field}")
    print("Verified seven evidence tables and 44 complete input/expected files", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="directory for the portable binary corpus")
    parser.add_argument("--build", type=Path, help="scratch directory for upstream code, binaries and text data")
    parser.add_argument("--verify-only", action="store_true", help="verify an existing scratch corpus without rebuilding")
    parser.add_argument("--pbbs-checkout", type=Path, help="clean pinned local Git checkout including parlaylib")
    parser.add_argument("--nas-archive", type=Path, help="locally cached official NPB 3.4.4 .tar.gz")
    parser.add_argument("--gensort-archive", type=Path, help="locally cached official gensort 1.5 .tar.gz")
    args = parser.parse_args()
    output = args.output.resolve()
    if args.verify_only:
        verify(output)
        return
    if not args.build:
        parser.error("--build is required to generate the fixtures")
    build = args.build.resolve()
    repo = LEAF.parents[1]
    if any(p == repo or repo in p.parents for p in (build, output)):
        parser.error("choose scratch directories outside the repository")
    if build == output or build in output.parents or output in build.parents:
        parser.error("choose separate non-nested --build and --output directories")
    (output / "keys").mkdir(parents=True, exist_ok=True)
    key_rows = pbbs.generate(build / "pbbs", output, args.pbbs_checkout)
    key_rows.extend(nas.generate(build / "nas", output, args.nas_archive))
    key_rows.extend(synthetic.generate(output))
    table(output / "manifest.csv", KEY_FIELDS, key_rows)
    records.build_and_validate(build / "gensort", output, args.gensort_archive)
    verify(output)


if __name__ == "__main__":
    main()
