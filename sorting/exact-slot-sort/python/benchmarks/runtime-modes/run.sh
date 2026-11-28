#!/bin/sh
# Requires the original confirmation sort fixtures, two shared libraries, interval fixtures and runtime executables.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
manifest=$1; interval=$2; native=$3; std=$4; out=$5
mkdir -p "$out"
out=$(cd "$out" && pwd)
py=${PYTHON:-python3}
pypy=${PYPY:-pypy3}
ruby=${RUBY:-ruby}
lock="$repo/sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py"
study="$repo/sorting/exact-slot-sort/python/benchmarks/release-qualification"
"$py" "$here/build_cython.py" "$repo" "$out/extensions"
for mode in cpython cython pypy pypy-interpreter; do
  case "$mode" in
    cpython) set -- "$py"; compiled=- ;;
    cython) set -- "$py"; compiled="$out/extensions" ;;
    pypy) set -- "$pypy"; compiled=- ;;
    pypy-interpreter) set -- "$pypy" --jit off; compiled=- ;;
  esac
  if [ "$compiled" = "-" ]; then
    "$py" "$lock" "$@" "$here/python_sort.py" "$repo" "$manifest" "$native" "$std" "$out/sort-$mode.csv"
  else
    "$py" "$lock" "$@" "$here/python_sort.py" "$repo" "$manifest" "$native" "$std" "$out/sort-$mode.csv" --compiled "$compiled"
  fi
  "$py" "$lock" "$@" "$here/python_interval.py" "$repo" "$compiled" "$interval" "$out/interval-$mode.csv"
done
for mode in interpreter yjit zjit; do
  case "$mode" in
    interpreter) set -- "$ruby" --disable-yjit --disable-zjit ;;
    yjit) set -- "$ruby" --yjit ;;
    zjit) set -- "$ruby" --zjit ;;
  esac
  "$py" "$lock" "$@" "$study/native-ruby.rb" "$repo" "$native" "$std" "$manifest" "$out/sort-ruby-$mode.csv"
  "$py" "$lock" "$@" "$repo/intervals/anchor-mask-counter/ruby/benchmarks/benchmark.rb" "$interval" "$out/interval-ruby-$mode.csv"
done
