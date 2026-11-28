#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
manifest=$1; interval=$2; native=$3; std=$4; out=$5
lock="$repo/sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py"
: "${JRUBY_JAR:?supply the path to jruby-complete.jar}"
for mode in jit interpreter; do
  case "$mode" in jit) set -- ;; interpreter) set -- -X-C ;; esac
  python3 "$lock" "${JAVA:-java}" -jar "$JRUBY_JAR" "$@" "$here/jruby_sort.rb" "$repo" "$manifest" "$native" "$std" "$out/sort-jruby-$mode.csv"
  python3 "$lock" "${JAVA:-java}" -jar "$JRUBY_JAR" "$@" "$repo/intervals/anchor-mask-counter/ruby/benchmarks/benchmark.rb" "$interval" "$out/interval-jruby-$mode.csv"
done
