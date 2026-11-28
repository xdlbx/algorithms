#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); build="$here/build"
py="${PYTHON:-python3}"; ruby="${RUBY:-ruby}"; jar="${FASTUTIL_JAR:?Supply the fastutil 8.5.16 JAR}"
repo="$build/source"; lock="$repo/sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py"
raw="$here/raw"; m="$build/fixtures/compiled/manifest.csv"; nat="$build/fixtures/native/manifest.csv"
for lang in "$@"; do
  echo "$lang starting"
  case "$lang" in
    java) "$py" "$lock" java -cp "$build/classes:$jar" Benchmark "$m" > "$raw/java.csv";;
    cpp) "$py" "$lock" "$build/cpp" "$(dirname "$m")" > "$raw/cpp.csv";;
    rust) "$py" "$lock" "$build/target/release/sort-study" "$m" > "$raw/rust.csv";;
    python) "$py" "$lock" "$py" "$here/native.py" "$repo" "$build/lib" "$nat" "$raw/python.csv";;
    ruby) "$py" "$lock" "$ruby" "$here/native.rb" "$repo" "$build/lib" "$nat" "$raw/ruby.csv";;
    *) exit 1;;
  esac
  wc -l "$raw/$lang.csv"
done
