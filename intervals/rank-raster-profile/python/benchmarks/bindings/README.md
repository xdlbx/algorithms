# Rank Raster Profile in Python and Ruby

A single call takes a sorted sequence of event ticks and a width and returns a sparse sequence of (peak occupancy, number of phases) pairs. Every phase from zero to width−1 contributes exactly once. The benchmark checks the complete returned sequence against three independently computed physical/capacity/residue answers. The [prospective protocol](PLAN.md) separates ordinary Python lists and Ruby arrays from already-packed native-endian buffers. All per-call conversions and full result materialization are charged.

## Primary results

Neither the pure API nor the optional native API qualified in CPython or CRuby on any of the four widths in either representation. The same-wrapper interleaved histogram controls frequently set the fastest time. The packed native implementation sometimes reached the 10% median margin, but a qualifying setting also required every date to beat every control in both workers and both stages. All paired primary timings met the resolution rule.

| Runtime | Candidate | Input | Fastest-control wins / 128 date measurements | Passing arms / 16 | Qualifying widths / 4 |
|---|---|---|---:|---:|---:|
| CPython | Native | Ordinary list | 42/128 | 0/16 | 0/4 |
| CPython | Native | Prepacked | 84/128 | 2/16 | 0/4 |
| CRuby | Native | Ordinary array | 42/128 | 0/16 | 0/4 |
| CRuby | Native | Prepacked | 60/128 | 1/16 | 0/4 |
| CPython | Pure | Ordinary list | 0/128 | 0/16 | 0/4 |
| CPython | Pure | Prepacked | 0/128 | 0/16 | 0/4 |
| CRuby | Pure | Ordinary array | 0/128 | 0/16 | 0/4 |
| CRuby | Pure | Prepacked | 0/128 | 0/16 | 0/4 |

Each row has 16 physical days × four widths × two worker measurements. An arm contains eight dates in one worker at one width and stage. The smallest and largest arm medians on prepacked input were 0.836–1.357 candidate/fastest in CPython and 0.758–1.338 in plain CRuby. For example, native CPython at 60 seconds won 8, 6, 4 and 7 dates in workers A discovery, A confirmation, B discovery and B confirmation, respectively.

## Supplementary runtime observations

PyPy, Cython, YJIT, ZJIT and JRuby each ran all four widths on a single date per stage in one worker. Numbers below count date-and-width cells that beat every eligible comparator. They describe two days per runtime and cannot qualify a release.

| Runtime | Pure, ordinary | Pure, packed | Native, ordinary | Native, packed |
|---|---:|---:|---:|---:|
| PyPy | 6/8 | 0/8 | 1/8 | 1/8 |
| Cython | 0/8 | 0/8 | 1/8 | 5/8 |
| YJIT | 0/8 | 0/8 | 1/8 | 6/8 |
| ZJIT | 0/8 | 0/8 | 4/8 | 3/8 |
| JRuby | 0/8 | 0/8 | 3/8 | 1/8 |

At 900 seconds the pure PyPy ordinary-list routine took 0.841 and 0.832 of the independent pure histogram comparator's time on the April and November dates. These two days suggest a runtime-specific hypothesis. The independent eight-date arms and fresh-worker replication required for a release were not part of this supplementary panel. All 18 raw files and the three output tables are pinned in the [evidence checksums](RESULTS.sha256).

A subsequent preregistered test of that hypothesis used 16 other dates. PyPy won 30 of 32 comparisons with the original histogram and zero against the expanded independent panel. [900-second PyPy replication](../pypy-900/)

The packed Ruby/Fiddle lead at 60 seconds was also followed up on 16 other dates. Fiddle Rank Raster won 31 of 32 YJIT comparisons with the original panel. Via a direct C extension the candidate won 25 of 32 against the expanded independent panel. [Ruby extension study](../../../ruby/benchmarks/packed-60/)

## Controls

The independent pure controls include cumulative occupancy counts with aligned row maxima, a previous pruned bin-pair implementation, a folded chronological sliding-window scan, and a residue-event sweep. CPython/Cython also use NumPy. The dense kernels compare a count and cumulative sum in either 64- or 32-bit storage, sorted array boundary searches, and a scatter of ranks at the unique run ends followed by maximum accumulation. The 32-bit count path has a range guard. Ordinary lists receive an extra explicit list-to-array-then-bincount conversion contender. Already-packed input can supply NumPy directly with a buffer view. [NumPy counts](https://numpy.org/doc/stable/reference/generated/numpy.bincount.html) · [Sorted search](https://numpy.org/doc/stable/reference/generated/numpy.searchsorted.html) · [Accumulation](https://numpy.org/doc/stable/reference/generated/numpy.ufunc.accumulate.html)

The eight native controls use a single frequency histogram, four or eight independent histogram banks, a sorted rank merge, a chronological maxima scan, and a single shared histogram updated from four, eight or sixteen input streams. The compiled candidate and every compiled comparator use the same C++ library, statement-level bounds checks, unsigned ticks, ABI wrapper, output allocation and result decoding in the caller. Ordinary inputs are packed inside every invocation. For preexisting packed inputs, Ruby pure methods must decode a new array inside the callable, while Python methods that directly support a native-endian array may access it in that representation. Ruby's native API accepts a frozen native-endian byte String and Python's native API accepts a writable `array('Q')`. The contract requires callers to preserve input bytes for the duration of a query.

## Reproduce

Run from this directory. Build the [corpus](../corpus/README.md) and use the same fixture directory and lock for all workers. Each raw worker file records three distinct, randomized batches per method, input representation and query, with the actual answer, elapsed nanoseconds and call count. Startup, synthetic warmup, raw file decoding and equality checks occur outside each timing. The primary CPython command needs NumPy and the Ruby native comparison uses Fiddle.

```sh
c++ -O3 -std=c++17 -fPIC -shared -DRR_BENCHMARK ../../../cpp/native/rank_raster.cpp -o /tmp/librank-study.so
python3 test_controls.py /tmp/librank-study.so
python3 test_rank_widths.py /tmp/librank-study.so
ruby ../../../ruby/benchmarks/test_controls.rb /tmp/librank-study.so
python3 run.py --mode cpython --fixtures /tmp/rank-raster-fixtures --library /tmp/librank-study.so --lock /tmp/profile-study.lock -- python3
python3 run.py --mode cruby --fixtures /tmp/rank-raster-fixtures --library /tmp/librank-study.so --lock /tmp/profile-study.lock -- ruby --disable-yjit
python3 run.py --mode pypy --fixtures /tmp/rank-raster-fixtures --library /tmp/librank-study.so --lock /tmp/profile-study.lock -- pypy3
python3 run.py --mode yjit --fixtures /tmp/rank-raster-fixtures --library /tmp/librank-study.so --lock /tmp/profile-study.lock -- ruby --yjit
python3 run.py --mode zjit --fixtures /tmp/rank-raster-fixtures --library /tmp/librank-study.so --lock /tmp/profile-study.lock -- ruby --zjit
python3 run.py --mode jruby --fixtures /tmp/rank-raster-fixtures --library /tmp/librank-study.so --lock /tmp/profile-study.lock -- jruby
```

For Cython, compile each of the four pure Python modules with the same settings. Use a virtual environment with Cython, setuptools and NumPy. The worker verifies that native extensions were actually loaded.

```sh
python3 build_cython.py /tmp/rank-study-ext
RANK_STUDY_REPO="$(cd ../../../../.. && pwd)" RANK_STUDY_EXT=/tmp/rank-study-ext \
  python3 run.py --mode cython --fixtures /tmp/rank-raster-fixtures --library /tmp/librank-study.so --lock /tmp/profile-study.lock -- python3
python3 summarize.py
```

[Fixture population and answers](../corpus/README.md) · [Python raw timing batches](results) · [Ruby raw timing batches](../../../ruby/benchmarks/results) · [Matched per-date comparisons](pairs.csv) · [Worker-stage summaries](summary.csv) · [Qualification decisions](decision.csv)

## Host and scope

The recorded host was an Apple M1 Pro running arm64 macOS 15.7.7. The main Python panel used CPython 3.12.13 and NumPy 2.5.5. The main Ruby panel used CRuby 4.0.6 with both JITs disabled. Other modes were PyPy 8.0.1 (Python 3.12.15), Cython 3.3.2 on CPython 3.12.13 with NumPy 2.5.5, CRuby 4.0.6 with YJIT or ZJIT, and JRuby 10.1.3.0 on OpenJDK 25.0.5.1. Each native-enabled mode uses the same arm64 study library; its Apple clang 17.0.0 command and local artifact digest appear in the [native build record](NATIVE-BUILD.txt). Fresh workers provide timing replication on one machine. The 16 source dates supply the independent input groups; the four widths on each day use that same array.

The [premeasurement source hashes](FREEZE.sha256) cover the candidate, comparators, schedules and summarizer. The public raw files include the full profile and fixture hash on every batch. To validate an existing checkout without running timers, execute `python3 summarize.py` and compare its three tables to their saved copies. From the research repository root, `shasum -a 256 -c intervals/rank-raster-profile/python/benchmarks/bindings/FREEZE.sha256` verifies the timed source versions.
