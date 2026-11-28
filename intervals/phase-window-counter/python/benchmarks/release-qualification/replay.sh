#!/bin/sh
# Rebuild the four benchmark executables and collect both qualification panels.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
out=${1:?supply a fresh output directory}
mkdir -p "$out"
out=$(cd "$out" && pwd)
py=${PYTHON:-python3}
java=${JAVA:-java}
javac=${JAVAC:-javac}
ruby=${RUBY:-ruby}
cargo=${CARGO:-cargo}
phase="$repo/intervals/phase-window-counter"
anchor="$repo/intervals/anchor-mask-counter"
lock="$repo/sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py"
mkdir -p "$out/classes"
"$javac" -d "$out/classes" "$phase/java/PhaseWindowCounter.java" "$phase/java/PhaseBench.java" "$anchor/java/AnchorMaskCounter.java" "$anchor/java/benchmarks/AnchorBench.java" "$anchor/java/benchmarks/Projected.java"
CARGO_TARGET_DIR="$out/target" RUSTFLAGS='-C target-cpu=native' "$cargo" build --locked --release --manifest-path "$anchor/rust/benchmarks/Cargo.toml"
for panel in phase-confirm interval-confirm; do
    fixtures="$out/$panel/fixtures"
    raw="$out/$panel/raw"
    mkdir -p "$raw"
    case "$panel" in
      phase-confirm) "$py" "$here/$panel/generate.py" "$fixtures" ;;
      interval-confirm) "$py" "$here/$panel/generate.py" "$repo" "$fixtures" ;;
    esac
    "$py" "$lock" "$py" "$anchor/python/benchmarks/benchmark.py" "$fixtures" "$raw/python.csv"
    "$py" "$lock" "$ruby" --disable-yjit "$anchor/ruby/benchmarks/benchmark.rb" "$fixtures" "$raw/ruby.csv"
    "$py" "$lock" "$java" -Xms1g -Xmx1g -cp "$out/classes" AnchorBench "$fixtures" "$raw/java.csv"
    "$py" "$lock" "$out/target/release/anchor-mask-benchmark" "$fixtures" "$raw/rust.csv"
    "$py" "$here/$panel/summarize.py" "$raw" > "$out/$panel/ratios.csv"
done
sh "$here/interval-confirm/service.sh" "$repo" "$out/service"
