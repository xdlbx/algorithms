"""Reproduce the Python and Ruby source-coverage tables of the three interval studies."""
import argparse
import csv
import difflib
import hashlib
import io
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[4]
ALGORITHMS = ("cadence-fold-counter", "peak-pair-profile", "rank-raster-profile")
RANK = ROOT / "intervals/rank-raster-profile"
SUPPORT = ROOT / "sorting/exact-slot-sort/ruby/test_support"
HEADER = ("language", "suite", "executable_lines_hit", "executable_lines", "branches_hit", "branches")


def executable(name):
    # Preserve a venv interpreter's symlink while making relative paths usable in subprocesses.
    path = shutil.which(name)
    if path is None:
        raise ValueError(f"Executable not found: {name}")
    return os.path.abspath(path)


def build_libraries(compiler, temporary):
    if sys.platform == "darwin":
        link, suffix = "-dynamiclib", ".dylib"
    elif sys.platform.startswith("linux"):
        link, suffix = "-shared", ".so"
    else:
        raise ValueError("The native coverage replay supports macOS and Linux.")
    source = RANK / "cpp/native/rank_raster.cpp"
    production = temporary / ("rank-production" + suffix)
    study = temporary / ("rank-study" + suffix)
    for target, flags in ((production, []), (study, ["-DRR_BENCHMARK"])):
        subprocess.run([*compiler, "-std=c++17", "-O2", "-fPIC", link, *flags, str(source),
                        "-o", str(target)], check=True)
    return production, study


def python_coverage(python, leaf, temporary, env):
    slug = leaf.name
    module = slug.replace("-", "_")
    directory = leaf / "python"
    data = temporary / (slug + ".coverage")
    report = temporary / (slug + "-python.json")
    env = dict(env, COVERAGE_FILE=str(data), PYTHONPATH=str(directory))
    cov = [python, "-m", "coverage"]
    run = [*cov, "run", "--branch", "--source", module]
    subprocess.run([*run, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"test_{module}.py"],
                   cwd=directory, env=env, check=True)
    if leaf == RANK:
        subprocess.run([*run, "--append", str(leaf / "cpp/native/test_python.py"), env["RR_NATIVE"]],
                       cwd=directory, env=env, check=True)
    subprocess.run([*cov, "json", "--quiet", "-o", str(report)], cwd=directory, env=env, check=True)
    files = json.loads(report.read_text(encoding="utf8"))["files"]
    if set(files) != {module + ".py"}:
        raise ValueError(f"Unexpected measured Python source for {slug}: {list(files)}")
    stats = files[module + ".py"]["summary"]
    return ("Python", "unittest via pytest", stats["covered_lines"], stats["num_statements"],
            stats["covered_branches"], stats["num_branches"])


def ruby_coverage(ruby, leaf, framework, temporary, env):
    module = leaf.name.replace("-", "_")
    report = temporary / f"{leaf.name}-{framework}.csv"
    subprocess.run([ruby, "-rbundler/setup", str(SUPPORT / "measure.rb"), framework], cwd=leaf / "ruby",
                   env=dict(env, RUBY_COVERAGE_CSV=str(report)), check=True)
    with report.open(newline="", encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    relative = f"lib/{module}.rb"
    source_hash = hashlib.sha256((leaf / "ruby" / relative).read_bytes()).hexdigest()
    if len(rows) != 1 or (rows[0]["algorithm"], rows[0]["framework"], rows[0]["file"],
                         rows[0]["source_sha256"]) != (leaf.name, framework, relative, source_hash):
        raise ValueError(f"Unexpected {framework} measurement scope for {leaf.name}")
    return ("Ruby", framework, *(int(rows[0][key]) for key in
                                 ("lines_hit", "lines_total", "branches_hit", "branches_total")))


def table_text(rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(HEADER)
    writer.writerows(rows)
    return stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python", default=sys.executable, help="Python running pytest and coverage.py")
    parser.add_argument("--ruby", default=os.environ.get("RUBY", "ruby"), help="Ruby executable for both frameworks")
    parser.add_argument("--cxx", help="C++17 compiler executable (default: CXX or c++)")
    parser.add_argument("--output-dir", type=Path, help="retain measured CSVs and detailed source reports here")
    parser.add_argument("--update", action="store_true", help="write all three stored tables after every suite passes")
    args = parser.parse_args()
    python = executable(args.python)
    ruby = executable(args.ruby)
    compiler = [executable(args.cxx)] if args.cxx else shlex.split(os.environ.get("CXX", "c++"))
    if not compiler:
        parser.error("CXX must name a compiler")
    compiler[0] = executable(compiler[0])
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
               BUNDLE_GEMFILE=str(SUPPORT / "Gemfile"), BUNDLE_FROZEN="true")
    for name in ("PYTHONOPTIMIZE", "PYTEST_ADDOPTS", "SPEC_OPTS"):
        env.pop(name, None)

    with TemporaryDirectory(prefix="interval-coverage-") as where:
        temporary = Path(where)
        config = temporary / ".coveragerc"
        config.write_text("[run]\nbranch = True\n", encoding="utf8")
        env["COVERAGE_RCFILE"] = str(config)
        production, study = build_libraries(compiler, temporary)
        native = RANK / "cpp/native"
        subprocess.run([python, str(native / "test_python.py"), str(production)],
                       env=dict(env, PYTHONPATH=str(RANK / "python")), check=True)
        subprocess.run([ruby, "-rbundler/setup", "-I", str(RANK / "ruby/lib"), str(native / "test_ruby.rb"),
                        str(production)], env=env, check=True)
        print("Production-only shared-library checks passed in Python and Ruby.", flush=True)
        env["RR_NATIVE"] = str(study)

        measured = {}
        for slug in ALGORITHMS:
            leaf = ROOT / "intervals" / slug
            rows = [python_coverage(python, leaf, temporary, env)]
            rows.extend(ruby_coverage(ruby, leaf, framework, temporary, env) for framework in ("minitest", "rspec"))
            measured[slug] = table_text(rows)
            print(f"\n{slug}\n{measured[slug]}", flush=True)

        if args.output_dir:
            args.output_dir.mkdir(parents=True, exist_ok=True)
            for slug, contents in measured.items():
                (args.output_dir / f"{slug}-summary.csv").write_text(contents, encoding="utf8")
            for report in sorted([*temporary.glob("*-python.json"), *temporary.glob("*.csv")]):
                shutil.copyfile(report, args.output_dir / report.name)

    mismatches = []
    for slug, contents in measured.items():
        stored = ROOT / "intervals" / slug / "python/paper/test-coverage.csv"
        expected = stored.read_text(encoding="utf8") if stored.exists() else ""
        if expected == contents:
            continue
        if args.update:
            stored.write_text(contents, encoding="utf8")
            print(f"Updated {stored.relative_to(ROOT)}")
        else:
            mismatches.append("".join(difflib.unified_diff(expected.splitlines(True), contents.splitlines(True),
                                    fromfile=str(stored.relative_to(ROOT)), tofile=f"{slug} measured")))
    if mismatches:
        print("".join(mismatches), file=sys.stderr)
        return 1
    print("All three stored coverage tables match the measured counts.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
