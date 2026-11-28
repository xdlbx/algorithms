#!/bin/sh
set -eu
repo=$1
out=$2
here=$(cd "$(dirname "$0")" && pwd)
py=${PYTHON:-python3}
javac=${JAVAC:-javac}
java=${JAVA:-java}
mkdir -p "$out/classes"
a="$repo/intervals/anchor-mask-counter"
p="$repo/intervals/phase-window-counter"
"$javac" -d "$out/classes" "$p/java/PhaseWindowCounter.java" "$p/java/PhaseBench.java" "$a/java/AnchorMaskCounter.java" "$a/java/benchmarks/AnchorBench.java" "$a/java/benchmarks/Projected.java" "$here/WarmService.java"
"$py" "$here/generate.py" "$repo" "$out/warm" 9001
for seed in 18001 28001 38001; do
  "$py" "$here/generate.py" "$repo" "$out/fixtures-$seed" "$seed"
  mkdir -p "$out/run-$seed"
  "$py" "$repo/sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py" "$java" -Xms1g -Xmx1g -cp "$out/classes" WarmService "$out/warm" "$out/fixtures-$seed" "$out/run-$seed/java.csv"
  "$py" "$here/summarize.py" "$out/run-$seed" > "$out/ratios-$seed.csv"
done
