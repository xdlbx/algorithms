# Does Rank Raster get faster on PyPy?

On an Apple M1 Pro, PyPy's JIT made Rank Raster's pure-Python function about 28–30 times as fast as the same function with the JIT disabled. A simpler Python sliding or fused frequency counter still finished first on **all 16 taxi dates, in both workers**. At the median, Rank Raster took **11.7–18.2% more time** than the fastest independent method. The Python implementation remains research-only. [Paper, page 13](../../../Rank-Raster-Profile.pdf) · [Registered design](PLAN.md) · [Per-date comparisons](pairs.csv)

![Elapsed-time ratios for PyPy with and without its JIT and for CPython, separately against Python source and the whole panel](comparison.png)

## What replicated

The earlier screen reported a win over a Python frequency histogram on two other dates. On the new dates, Rank Raster with the JIT used **14.4–17.2% less median time** against that same histogram. It won 30 of 32 comparisons. The two losses were on different dates and in different workers. A rolling frequency window was fastest in 27 comparisons and a fused frequency/cumulative-count loop in the other five. Both count the events at each timestamp. The rolling version then updates each width-900 window by adding the entering count and subtracting the leaving count. [Original screen](../bindings/) · [Competitor implementations](controls.py)

| Runtime | Rank Raster wins against original histogram | Rank Raster wins against fastest independent method | Rank Raster / fastest independent, range of four medians | Median Rank Raster time | Median fastest independent time |
|---|---:|---:|---:|---:|---:|
| PyPy 8.0.1, JIT enabled | 30/32 | 0/32 | 1.117–1.182× | 207 µs | 178 µs |
| PyPy 8.0.1, JIT disabled | 0/32 | 0/32 | 5.191–6.273× | 5,875 µs | 1,065 µs |
| CPython 3.12.13 | 0/32 | 0/32 | 8.904–9.481× | 3,733 µs | 408 µs |

The two time columns are separate medians over 32 date-and-worker observations. The ratio column pairs methods on each date before taking the median within each month and worker. Adding implementations that use Rank Raster's own overwrite mechanism preserved all three release decisions. [All 48 group summaries](summary.csv) · [Release tests](decisions.csv) · [Result checksums](RESULTS.sha256)

## The cost of calling compiled code

A separate analysis paired the same dates across PyPy modes. The warmed pure function used 3.36–3.53% of its JIT-off time at the four group medians. On PyPy with its JIT running, it also beat the fastest of the nine compiled C++ calls on every date in both workers, using 61.9–63.1% less median time. Each native call received a Python list, packed it, called the compiled function, and returned Python objects. These figures describe the full call. The experiment did not separately time list packing, the compiled kernel, or result conversion. The existing packed-buffer study addresses a different caller. [Diagnostic pairs](diagnostics.csv) · [Diagnostic calculation](diagnostics.py) · [Packed-buffer evidence](../bindings/)

## Inputs and timing

The first 32,768 eligible yellow-taxi pickups supplied an ordinary sorted Python list for each of eight March and eight September 2019 dates, with duplicates. Each call requested the complete distribution of peak loads for all 900 possible integer clock alignments. Three independent algorithms agreed on every expected output. March supplied discovery and September supplied confirmation. Dates were fixed before timing. Two workers repeat the same dates, yielding 16 independent date inputs and 32 paired measurements per mode. This is a study-defined application of NYC's published trip records. [Data provenance, availability and checksums](fixtures/) · [NYC TLC trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)

Each process began fresh. Method and date orders were shuffled over three rounds. Five independent Python controls supplemented the existing pure, compiled and numeric competitors. PyPy tested 19 methods. CPython tested 24, including five NumPy 2.5.5 contenders. NumPy was absent from the measured PyPy installation. Every one of 29,967 timed calls returned the complete expected result across 5,952 batches. Full-call timing included allocations and conversions. Fixture reading, checking, interpreter startup, library loading and synthetic warmup were measured separately or excluded from the timer. The four JIT-enabled workers each recorded 136 compilation events during warmup. The four JIT-off workers recorded zero. [Raw timings and process receipts](raw/) · [Versions, startup and call counts](processes.csv) · [PyPy JIT settings](https://doc.pypy.org/en/latest/jit_help.html)

The scope is one arm64 Mac, sorted ordinary lists of this size, one window width, and warmed calls. The older two-date screen informed the choice of width. Direct package registry users, cold one-shot scripts, other processors and other input representations are outside the measured population. Python already had a research implementation, so this follow-up adds zero languages or respondents to the catalog's potential reach. [Deduplicated language survey and exclusions](../../../../../sorting/exact-slot-sort/python/release/language-roster/)

## Correctness checks

The differential suite checked 4,771 inputs and widths against every applicable method. Cases include exhaustive small lists, duplicate-heavy and sparse inputs, translation to the upper end of the unsigned 64-bit range, changes between calls and one million events. CPython with NumPy ran 114,504 method comparisons and PyPy ran 90,649. Separate tests exercise invalid widths, optional dependencies, sparse routing and rejection of damaged timing records. With coverage.py 7.17.5, the local competitor module reached all 148 executable statements and 70 branches independently on CPython and PyPy. The five new control bodies account for 106 statements and 56 branches of that total. These are source coverage figures. [Coverage counts](control-coverage.csv) · [Differential tests](test_controls.py) · [Boundary tests](test_control_edges.py) · [Evidence-integrity tests](test_evidence.py)

Lean proves that shifting a half-open window one integer step updates its occupancy by its entering and leaving multiplicities. By induction, the rolling counts and their per-phase maxima agree with direct counting, including negative origins and repeated ticks. The comparator's padded row count covers every occupied bin at every phase. The language tests exercise the implementations of that recurrence. [Standalone rolling-window proof](RollingWindow.lean) · [Original Rank Raster proof](../../../RankRasterProfile.lean)

## Reproduce

Run from this directory. The analyzer checks date coverage, method order, all full outputs, batch resolution, runtime receipts, and the set of twelve processes before computing paired ratios from exact fractions. The archived measurements replay using Python's standard library.

```sh
out=$(mktemp -d)
python3 analyze.py --output "$out"
python3 diagnostics.py --output "$out/diagnostics.csv"
for table in pairs summary decisions processes diagnostics; do
  cmp "$table.csv" "$out/$table.csv" || exit 1
done
python3 -m unittest test_evidence
lean +leanprover/lean4:v4.36.0 -DwarningAsError=true RollingWindow.lean
```

For new timings, use a CPython 3.12 installation with NumPy, a PyPy 3.12 executable and a C++17 compiler. The original run used PyPy 8.0.1, CPython 3.12.13, NumPy 2.5.5 and Apple clang 17.0.0 on macOS 15.7.7. Supply the full paths to your interpreters. The runner controls the PyPy JIT switch, serializes the workers and requires a fresh measurement directory. The checked release sources and the C++ timing library have distinct entry points. [Native library build](../bindings/NATIVE-BUILD.txt) · [Preregistered source and input hashes](FROZEN.sha256)

```sh
out=$(mktemp -d)
python3 prepare.py unpack "$out/fixtures"
python3 prepare.py verify "$out/fixtures"
lib="$out/librank.dylib"
c++ -O3 -std=c++17 -fPIC -shared -DRR_BENCHMARK ../../../cpp/native/rank_raster.cpp -o "$lib"
RANK_TEST_LIBRARY="$lib" /path/to/pypy3.12 test_controls.py
RANK_TEST_LIBRARY="$lib" /path/to/python3.12 test_controls.py
RANK_TEST_LIBRARY="$lib" /path/to/pypy3.12 -m unittest discover -p 'test_*.py'
RANK_TEST_LIBRARY="$lib" /path/to/python3.12 -m coverage run --branch --include='*/pypy-900/controls.py' \
  -m unittest discover -p 'test_control*.py'
/path/to/python3.12 -m coverage report
python3 run.py --fixtures "$out/fixtures" --library "$lib" --out "$out/timing" \
  --pypy /path/to/pypy3.12 --cpython /path/to/python3.12 --lock "$out/timing.lock"
python3 analyze.py --raw "$out/timing" --output "$out/analysis"
```
