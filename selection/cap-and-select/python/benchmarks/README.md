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

## Upstream challenge and held-out confirmation

Use the January build above for `cap.dylib`. Set `ZSTD` to an absolute directory for the unmodified Zstandard checkout at `f8745da6ff1ad1e7bab384bd1f9d742439278e99`. The comparison uses actual upstream histogram code and times every step needed to return the same four uint32 results. [Frozen comparison plan](CHALLENGE.md) · [January challenge](results/january-challenge/summary.csv) · [July input hashes](july-fixtures.csv) · [July confirmation](results/july-confirmation/summary.csv)

```sh
make -C "$ZSTD/lib" libzstd.a
c++ -std=c++17 -O3 -Wall -Wextra -Werror -dynamiclib \
  -I"$ZSTD/lib/compress" "$B/zstd_adapter.cpp" "$ZSTD/lib/libzstd.a" -o challenger.dylib
python3 -B "$B/challenge.py" --lib ./cap.dylib --upstream ./challenger.dylib --test
mkdir -p january-challenge
for worker in A B; do
  python3 -B "$B/challenge.py" --lib ./cap.dylib --upstream ./challenger.dylib \
    --arrays arrays --phase january --worker "$worker" --output "january-challenge/$worker.csv"
done
python3 -B "$B/replay_challenge.py" january-challenge > january-challenge/summary.csv
```

To reproduce the held-out arm after the January check passes, run:

```sh
python3 -B "$B/fetch_confirmation.py" july-arrays july-fixtures.csv
cmp july-fixtures.csv "$B/july-fixtures.csv" || exit 1
mkdir -p july-confirmation
for worker in A B; do
  python3 -B "$B/challenge.py" --lib ./cap.dylib --upstream ./challenger.dylib \
    --arrays july-arrays --phase july --worker "$worker" --output "july-confirmation/$worker.csv"
done
python3 -B "$B/replay_challenge.py" july-confirmation > july-confirmation/summary.csv
```
