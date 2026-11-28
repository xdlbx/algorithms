#!/bin/sh
# Input directory contains a generated manifest.csv. The output directory is for this panel alone.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
fixture=$(CDPATH= cd -- "${1:?generated fixture directory required}" && pwd)
mkdir -p "${2:?new output directory required}"
out=$(CDPATH= cd -- "$2" && pwd)
bench=$(dirname "$here")
anchor=$(CDPATH= cd -- "$bench/../.." && pwd)
lock="$bench/with_timing_lock.py"
: "${STUDY_JAVA_CP:?supply Benchmark classes and the fastutil jar}"
: "${STUDY_RUST_BIN:?supply native release sort-study binary}"
"${STUDY_PYTHON:-python3}" "$lock" "${STUDY_JAVA:-java}" -Xms1g -Xmx1g -cp "$STUDY_JAVA_CP" Benchmark "$fixture/manifest.csv" > "$out/java.tmp"
mv "$out/java.tmp" "$out/java.csv"
"${STUDY_PYTHON:-python3}" "$lock" "$STUDY_RUST_BIN" "$fixture/manifest.csv" > "$out/rust.tmp"
mv "$out/rust.tmp" "$out/rust.csv"
"${STUDY_PYTHON:-python3}" "$lock" "${STUDY_PYTHON:-python3}" "$bench/benchmark.py" --manifest "$fixture/manifest.csv" --output "$out/python.tmp"
mv "$out/python.tmp" "$out/python.csv"
"${STUDY_PYTHON:-python3}" "$lock" "${STUDY_RUBY:-ruby}" "$anchor/ruby/benchmarks/benchmark.rb" "$fixture/manifest.csv" "$out/ruby.tmp"
mv "$out/ruby.tmp" "$out/ruby.csv"
