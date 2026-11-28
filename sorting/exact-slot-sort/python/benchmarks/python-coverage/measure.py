"""Run each Python port's shared unittest/pytest suite and report measured branches."""

import argparse
import csv
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from importlib.metadata import version


def capture(directory, args, log, env):
    proc = subprocess.run(
        [sys.executable, *args],
        cwd=directory,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    log.write_text(proc.stdout)
    if proc.returncode:
        raise RuntimeError(f"{directory.name}: {proc.stdout}")
    return proc.stdout


def main(repo, output):
    output.mkdir(parents=True, exist_ok=True)
    all_rows = []
    for leaf in sorted(
        [*repo.glob("sorting/*/python"), *repo.glob("intervals/*/python")]
    ):
        slug = leaf.parent.name
        source = [slug.replace("-", "_") + ".py"]
        if leaf.parent.parent.name == "sorting":
            source.append("sorter.py")
        if slug == "phase-window-counter":
            source.append("counter.py")
        if slug == "mean-width-pair-sort":
            source.append("mean_width_pair_sort_native.py")
        env = dict(os.environ, COVERAGE_FILE=str(output / f"{slug}.coverage"))
        base = output / slug
        unittest_log = capture(
            leaf,
            [
                "-m",
                "coverage",
                "run",
                "--branch",
                "--include=" + ",".join(str(leaf / p) for p in source),
                "-m",
                "unittest",
                "discover",
                "-s",
                ".",
                "-p",
                "test*.py",
                "-v",
            ],
            base.with_suffix(".unittest.log"),
            env,
        )
        if "skipped=" in unittest_log:
            raise RuntimeError(
                f"Install the native compiler/library for complete coverage: {slug}"
            )
        data = base.with_suffix(".json")
        capture(
            leaf,
            ["-m", "coverage", "json", "-o", str(data)],
            base.with_suffix(".coverage.log"),
            env,
        )
        test_files = sorted(p.name for p in leaf.glob("test*.py"))
        pytest_log = capture(
            leaf,
            ["-m", "pytest", "-q", *test_files],
            base.with_suffix(".pytest.log"),
            env,
        )
        counts = (
            int(re.search(r"Ran (\d+) tests?", unittest_log).group(1)),
            int(re.search(r"(\d+) passed", pytest_log).group(1)),
        )
        if counts[0] != counts[1]:
            raise ValueError(f"Framework discovery disagreed for {slug}: {counts}")
        detail = json.loads(data.read_text())["files"]
        if set(detail) != set(source):
            raise ValueError(f"Unexpected source coverage for {slug}: {set(detail)}")
        for file, metric in sorted(detail.items()):
            s = metric["summary"]
            all_rows.append(
                dict(
                    algorithm=slug,
                    file=file,
                    unittest_tests=counts[0],
                    pytest_tests=counts[1],
                    lines_hit=s["covered_lines"],
                    lines_total=s["num_statements"],
                    branches_hit=s["covered_branches"],
                    branches_total=s["num_branches"],
                    missing_lines="|".join(map(str, metric["missing_lines"])),
                    missing_branches="|".join(
                        f"{a}->{b}" for a, b in metric["missing_branches"]
                    ),
                    python=sys.version.split()[0],
                    coverage=version("coverage"),
                    pytest=version("pytest"),
                )
            )
    with (output / "coverage.csv").open("w", newline="") as csvfile:
        writer = csv.DictWriter(csvfile, all_rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(all_rows)
    print("Wrote", output / "coverage.csv")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("repo", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    main(args.repo.resolve(), args.output.resolve())
