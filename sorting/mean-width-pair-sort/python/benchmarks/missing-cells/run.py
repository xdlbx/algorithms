"""Replay the existing five sorting harnesses without changing the original result files."""
import argparse
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
EXACT = HERE.parents[3] / "exact-slot-sort"
LOCK = EXACT / "python/benchmarks/with_timing_lock.py"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--fixtures", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--cpp", default=str(EXACT/"cpp/benchmarks/build/bench"))
    p.add_argument("--rust", default=str(EXACT/"rust/benchmarks/target/release/sort-study"))
    p.add_argument("--java", default="java")
    p.add_argument("--classpath", required=True, help="compiled Benchmark classes and fastutil jar")
    p.add_argument("--python", default=sys.executable, help="Python with pinned NumPy")
    p.add_argument("--ruby", default="ruby", help="Ruby with Numo and CSV available")
    args = p.parse_args()
    manifest = str(args.fixtures.resolve() / "manifest.csv")
    args.output.mkdir(parents=True,exist_ok=True)
    for lang, cmd in (
        ("cpp",[args.cpp, str(args.fixtures.resolve())]),
        ("java",[args.java,"-Xms1g","-Xmx1g","-cp",args.classpath,"Benchmark",manifest]),
        ("rust",[args.rust,manifest]),
        ("python",[args.python,str(EXACT/"python/benchmarks/benchmark.py"),"--manifest",manifest]),
        ("ruby",[args.ruby,str(EXACT/"ruby/benchmarks/benchmark.rb"),manifest]),
    ):
        dest = args.output/f"{lang}.csv"
        temporary = dest.with_suffix(".tmp")
        locked = [sys.executable,str(LOCK),*cmd]
        if lang in ("python","ruby"):
            if lang == "python":
                locked.append("--output")
            subprocess.run([*locked,str(temporary.resolve())],check=True)
        else:
            with temporary.open("w") as output:
                subprocess.run(locked,stdout=output,check=True)
        temporary.replace(dest)


if __name__ == "__main__":
    main()
