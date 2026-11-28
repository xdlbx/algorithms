#!/bin/bash
set -eu
here=$(cd "$(dirname "$0")/.." && pwd)
up="$here/upstream"
out="$here/bin"
cxx=${CXX:-c++}
args=(-std=c++20 -O3 -DNDEBUG -pthread -I"$up" -I"$up/parlaylib/include")
"$cxx" "${args[@]}" "$up/testData/sequenceData/randomSeq.C" -o "$out/randomSeq"
"$cxx" "${args[@]}" "$up/testData/sequenceData/exptSeq.C" -o "$out/exptSeq"
"$cxx" "${args[@]}" "$up/benchmarks/integerSort/bench/isortCheck.C" -o "$out/isortCheck"
for kernel in serialRadixSort parallelRadixSort; do
  "$cxx" "${args[@]}" -include "$up/benchmarks/integerSort/$kernel/isort.h" "$up/benchmarks/integerSort/bench/isortTime.C" -o "$out/$kernel"
done
