# Reproduce Cap and Select discovery

Discovery used Apple M1 Pro, macOS 15.7.7, Apple Clang 17 at `-O3`, Python 3.12 and NumPy 2.3.5. Each call returns four materialized uint32 values. The compared methods share the same input layout and have a 128 MiB scratch ceiling. [Frozen protocol](PROTOCOL.md) · [Fixture hashes](fixtures.csv) · [Worker A](results/A.csv) · [Worker B](results/B.csv) · [Decision replay](results/summary.csv) · [Process peak RSS](results/memory.csv)

## Commands

Start at the repository root. Use NumPy 2.3.5 and run the workers serially on a quiet machine. Use the eight discovery filenames and hashes to keep discovery and confirmation separate. [Original hourly downloads and terms](https://dumps.wikimedia.org/other/pageviews/2025/2025-01/)

```sh
B="$PWD/selection/cap-and-select/python/benchmarks"
mkdir -p /tmp/cap-and-select-study/discovery
cd /tmp/cap-and-select-study
for day in 01 02 03 04 05 06 07 08; do
  curl -fLsS --retry 2 --retry-delay 3 \
    "https://dumps.wikimedia.org/other/pageviews/2025/2025-01/pageviews-202501${day}-000000.gz" \
    -o "discovery/$day.gz" || exit 1
done
python3 -B "$B/extract.py" discovery arrays fixtures.csv
cmp fixtures.csv "$B/fixtures.csv"
c++ -std=c++17 -O3 -Wall -Wextra -Werror -dynamiclib "$B/../native.cpp" -o cap.dylib
export OPENBLAS_NUM_THREADS=1
python3 -B "$B/discover.py" --lib ./cap.dylib --test
for worker in A B; do
  python3 -B "$B/discover.py" --lib ./cap.dylib --arrays arrays --worker "$worker" --output "$worker.csv"
done
python3 -B "$B/summarize.py" . > summary.csv
python3 -B "$B/memory.py" ./cap.dylib arrays > memory.csv
```

The memory CSV uses a fresh process for each method and records the whole-process peak before and after one call. It includes the runtime and input. The scratch ceiling uses array allocation bounds independently of this RSS measurement. Run `python3 -B "$B/build_paper.py"` with ReportLab to rebuild the paper and chart from checked-in evidence. Run Lean 4.36 with `-DwarningAsError=true` on the study's `CapAndSelect.lean` from the repository root.
