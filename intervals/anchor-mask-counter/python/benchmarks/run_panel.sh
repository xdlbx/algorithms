#!/bin/sh
# Build and time all four methods panels against an existing fixtures directory.
set -eu
if [ "$#" != 2 ]; then
    echo "Usage: $0 FIXTURES OUTPUT-DIRECTORY" >&2
    exit 2
fi
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
leaf=$(CDPATH='' cd -- "$here/../.." && pwd)
root=$(CDPATH='' cd -- "$leaf/../.." && pwd)
old="$leaf/../phase-window-counter"
lock="$root/sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py"
py_bin=${PYTHON:-python3}
ruby_bin=${RUBY:-ruby}
java_bin=${JAVA:-java}
javac_bin=${JAVAC:-javac}
cargo_bin=${CARGO:-cargo}
mkdir -p "$2"
replay=$(CDPATH='' cd -- "$2" && pwd)
for lang in python ruby java rust; do
    mkdir -p "$replay/$lang/benchmarks"
done
fixtures=$(CDPATH='' cd -- "$1" && pwd)
mkdir -p "$replay/classes"
"$javac_bin" -d "$replay/classes" "$old/java/PhaseWindowCounter.java" "$old/java/PhaseBench.java" \
    "$leaf/java/AnchorMaskCounter.java" "$leaf/java/benchmarks/AnchorBench.java" "$leaf/java/benchmarks/Projected.java"
CARGO_TARGET_DIR="$replay/target" RUSTFLAGS='-C target-cpu=native' \
    "$cargo_bin" build --locked --release --manifest-path "$leaf/rust/benchmarks/Cargo.toml"
"$py_bin" "$lock" "$py_bin" "$here/benchmark.py" "$fixtures" "$replay/python/benchmarks/timings.csv"
"$py_bin" "$lock" "$ruby_bin" --disable-yjit "$leaf/ruby/benchmarks/benchmark.rb" \
    "$fixtures" "$replay/ruby/benchmarks/timings.csv"
"$py_bin" "$lock" "$java_bin" -Xms1g -Xmx1g -cp "$replay/classes" AnchorBench \
    "$fixtures" "$replay/java/benchmarks/timings.csv"
"$py_bin" "$lock" "$replay/target/release/anchor-mask-benchmark" \
    "$fixtures" "$replay/rust/benchmarks/timings.csv"
"$replay/target/release/verify-occupancy" "$fixtures" "$replay/occupancy-verification.csv"
"$py_bin" "$here/summarize.py" --schedule "$fixtures/schedule.csv" --raw-root "$replay" --output "$replay/summary"
