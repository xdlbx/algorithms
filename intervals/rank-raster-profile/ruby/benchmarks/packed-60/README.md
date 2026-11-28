# Rank Raster through Ruby’s native boundary

A direct CRuby C extension made the existing Rank Raster kernel cheaper to call on a packed String. On YJIT, it took **16.9–21.2% less median elapsed time** than the Fiddle binding to that same kernel. An independently implemented histogram exposed through the same extension narrowed the algorithm’s advantage to **1.9–6.2%**. Rank Raster won 25 of 32 date/worker comparisons. None of the four groups qualified under the 10% release rule. [Research paper, page 14](../../../Rank-Raster-Profile.pdf) · [Prospective design](PLAN.md) · [Every paired result](pairs.csv)

![Median elapsed-time savings across Ruby interfaces, algorithms and input representations](comparison.png)

## What was timed

The query asks how often each peak occupancy occurs as a one-minute reporting grid shifts through its 60 possible origins. A call starts with 32,768 sorted unsigned 64-bit pickup seconds and ends with a fresh Ruby Array of integer pairs. Inputs were either a frozen native-endian String or an ordinary Ruby Array. Callers that already hold a packed String can lend its 262,144 bytes to C++. Every native call starting from an Array pays to pack it. Pure Ruby controls unpack Strings inside their calls. No call receives a precomputed histogram. [API and example](../../) · [Binding source](ext/packed_rank_ext.c) · [Ruby extension API](https://docs.ruby-lang.org/en/4.0/extension_rdoc.html)

The NYC Taxi and Limousine Commission supplies the source data. We selected eight March and eight September 2019 dates before timing. Each date supplied the first 32,768 eligible pickups from 07:00 onward, retaining repeated civil seconds. The paired workers repeat the same eight dates per month. These dates are disjoint from the earlier two-date Ruby screen and the 900-second Python replication. There were 524,288 input records across 16 dates. Twelve dates had additional pickups tied with the last retained second. This is a study-defined application of public data. [Source extraction, ties and three independent oracles](fixtures/) · [NYC TLC trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)

## Where the time went

Each cell shows the range of four median changes in elapsed time. Parentheses give strict wins out of 32 date/worker comparisons. The middle columns hold the algorithm fixed and change its interface. The last columns compare extension Rank Raster with the fastest independent implementation on each date, allowing either binding or pure Ruby to win. Lower elapsed time favors the extension.

| CRuby 4.0.6 | Same kernel, packed String | Same kernel, ordinary Array | Fastest rival, packed String | Fastest rival, ordinary Array |
|---|---:|---:|---:|---:|
| Interpreter | 19.2–23.1% less (32) | 1.0–2.4% less (29) | 2.1–4.4% less (27) | 0.7–1.3% more (9, one tie) |
| YJIT | 16.9–21.2% less (32) | 1.8% less to 0.2% more (21) | 1.9–6.2% less (25) | 0.8–2.2% more (8) |
| ZJIT | 19.5–22.4% less (32) | 1.0–1.4% less (26) | 1.9–5.0% less (25) | 1.2–1.8% more (3) |

The original two-date packed YJIT screen used Fiddle. Against that earlier set of controls, Fiddle Rank Raster now won 31/32, with 13.2–19.5% lower median time. Against the expanded independent set it lost 32/32 on packed inputs. The fastest independent method in all 32 primary comparisons was an eight-stream frequency histogram with a scalar prefix sum through the direct extension. It updates one frequency array from eight positions in the sorted input, sums those frequencies, and computes the same phase maxima. [Controls and scopes](design.py) · [Kernel implementations](challenge.cpp) · [Wins, ties, losses and resolution](decisions.csv)

On packed YJIT calls the median across all 32 observations was 19.66 µs for extension Rank Raster and 20.74 µs for the best independent competitor. On the same dates, extension Rank Raster starting from an Array took **37.7–38.2 times as long** at the four group medians as starting from a preexisting packed String. These ratios compare full calls. Individual times for Array packing, pointer setup, decoding, native execution and garbage collection remain unmeasured. The C extension holds Ruby’s global VM lock during the kernel call. Concurrent callers were outside the study. [Matched kernel and binding times](boundaries.csv) · [Array-to-String time ratios](representations.csv)

## What the installed gem did

A second run called the local gem’s actual public API in four fresh YJIT processes. With packed Strings, `RankRasterPackedResearch.profile` won 24/32 date/worker comparisons. Median elapsed-time changes by group ranged from 5.2% less to 2.2% more than the fastest competitor. With ordinary Arrays it won 4/32. The installed Fiddle endpoint won 0/32 on packed Strings and 1/32 on Arrays. All 90,673 timed calls in 7,104 batches matched the full expected outputs. These are the same 16 physical dates as the primary experiment. [Installed package, raw timings and digest](package/replay/)

The local source gem was built twice with identical archive bytes, installed in an initially empty gem home with network and checkout access denied, and exercised from a separate directory. Its main extension and sparse Ruby fallback ran without Fiddle installed. Fiddle 1.1.8 was then installed from a local gem for the alternative interface. A relocated installation also passed. The tested build target was CRuby on arm64 macOS. [Build, install and use the research gem](package/)

## Experimental design and uncertainty

There were 37 methods per runtime and representation. Both native interfaces called the **same compiled library** for Rank Raster and 15 independent kernels. These include count histograms, banked and interleaved histograms, a sorted merge, a chronological scan, hand-unrolled streams with scalar or vector prefix, a rolling counter, and a fused cumulative-frequency loop. Five Ruby-source methods completed the panel. Primitive workspaces use 16-bit counters through 65,535 events where supported. Mode 6 forces 32-bit counters. The dense routes cap the width at 65,536 and require a coordinate span below 4,194,304 and at most 16 times the number of input events. They allocate in proportion to span, width, and maximum occupancy. The 60-wide native output workspace holds at most 960 bytes before Ruby materializes its result. [Build flags and binary hashes](BUILD.txt) · [Ruby adapter](panel.rb) · [Existing ABI](../../../cpp/native/)

March supplied discovery and September supplied confirmation. Each month and mode ran twice in a fresh process on one arm64 Apple M1 Pro with macOS 15.7.7. The three modes used the same CRuby 4.0.6 executable, Fiddle 1.1.8 and Apple clang 17.0.0. The process receipts identify which JIT was active. Each process randomized date, method and representation order over three rounds. The 12 processes produced **21,312 batches and 271,222 individually checked full outputs**. Startup took 49–62 ms, worker setup (imports, schedule parsing and native loading) 57–266 ms, and synthetic warmup 340–415 ms. Those costs precede the warm call timer. [Process and startup receipts](processes.csv) · [Raw measurements](raw/) · [CRuby YJIT documentation](https://docs.ruby-lang.org/en/4.0/jit/yjit_md.html)

| Primary packed YJIT result | Dates faster | Median time saved | Individual date results |
|---|---:|---:|---|
| March, worker A | 6/8 | 2.7% | 7.1% less to 2.7% more |
| March, worker B | 6/8 | 1.9% | 5.8% less to 1.4% more |
| September, worker A | 6/8 | 6.2% | 7.5% less to 5.7% more |
| September, worker B | 7/8 | 4.3% | 8.5% less to 2.0% more |

We took the median of three batch means for each method and then paired results on the same physical date. All batches cleared the timer-resolution criterion. The repeated workers measure timing variability on these fixed dates. The date ranges above describe dispersion within the selected sample. The prespecified release criterion requires every date faster and at least 10% lower median elapsed time in every primary group. The ordinary-Array arm and interpreter and ZJIT modes are sensitivity checks. JRuby has a different extension ABI and was outside this experiment. The earlier JRuby/Fiddle observations remain available. SQL engines, other processor families, other object representations and cold production calls were not tested. [Complete worker/month summaries](summary.csv) · [Earlier cross-runtime evidence](../../../python/benchmarks/bindings/)

The dated language inventory covers 14,099 respondents to the 2026 Stack Overflow language grid, including 13,924 who reported past use. The project already includes Ruby source, so this study adds **zero languages and zero respondents** to both catalog unions. Released Rust and C++ cover 4,925 potential respondents, and the eight source languages cover 12,973. These overlapping survey counts describe potential language reach. Package adoption and the frequency of packed Ruby workloads fall outside that survey. [Roster, exclusions and overlap calculation](../../../../../sorting/exact-slot-sort/python/release/language-roster/)

## Correctness and reproduction

The Ruby suite checked 101,158 complete outputs across the 37 methods and both representations. Another 380 assertions cover the registry, invalid widths, truncated words, GC pressure, and other API behavior. Cases include exhaustive small multisets, empty inputs, duplicates, unsigned extremes, 65,535/65,536 counter boundaries, misaligned slices, and a million events. A separate native oracle checked the seven added C++ kernels on 3,807 inputs, or 26,649 complete profiles. Optimized arm64, address- and undefined-behavior-instrumented arm64, and x86-64 under Rosetta all passed. Lean proves the mathematical rank construction and the recurrence for rolling windows. The runtime tests exercise the implementations and their boundaries. [Minitest suite](test_extension.rb) · [Native oracle](test_challenge.cpp) · [Rank proof](../../../RankRasterProfile.lean) · [Rolling-window proof](../../../python/benchmarks/pypy-900/RollingWindow.lean)

Ruby’s Coverage module recorded all 29 executable lines and all four branch outcomes in the study’s Ruby adapter. LLVM recorded 126/126 lines and 65/66 branch outcomes in the C extension, 144/146 and 66/68 in the seven added C++ controls, and 159/165 and 68/70 in the original native kernel file. These figures apply to the named files and the arm64 coverage build. Four RSpec examples exercise native status conversion, allocation failure, sparse fallback and partial libraries. A dedicated C++ process injects one failed allocation and checks the next call recovers for all 16 kernels. The null typed-data pointer in Ruby’s memory-size callback and the C++ vector length-error handler were among the uncovered paths. [Exact coverage results](coverage.csv) · [RSpec boundary checks](tests/native_status_spec.rb) · [Allocator recovery test](tests/test_abi.cpp)

Reproduce coverage on macOS with Clang, LLVM, CRuby, Fiddle, Minitest and RSpec, starting with an unused build directory.

```sh
out=$(mktemp -d)
python3 tests/coverage.py --ruby "$(ruby -rrbconfig -e 'puts RbConfig.ruby')" \
  --build "$out/instrumented" --report "$out/coverage.csv"
cmp coverage.csv "$out/coverage.csv"
```

Replay the published result tables from this directory using Python’s standard library. The pre-timing freeze uses paths relative to the repository root. [Frozen inputs and implementations](FROZEN.sha256) · [Archived result hashes](RESULTS.sha256)

```sh
out=$(mktemp -d)
python3 analyze.py --out "$out"
for table in pairs summary decisions boundaries representations processes; do
  cmp "$table.csv" "$out/$table.csv" || exit 1
done
python3 -m unittest test_evidence
root=$(git rev-parse --show-toplevel)
(cd "$root" && shasum -a 256 -c intervals/rank-raster-profile/ruby/benchmarks/packed-60/FROZEN.sha256)
shasum -a 256 -c RESULTS.sha256
```

For new macOS measurements, use a POSIX CRuby build with both JITs, Fiddle, Minitest and build tools. Run from a clean output directory. The fixture guide includes online and offline reconstruction from the original monthly releases.

```sh
study=$PWD
out=$(mktemp -d)
ruby_bin=$(ruby -rrbconfig -e 'puts RbConfig.ruby')
python3 prepare.py unpack "$out/fixtures"
python3 prepare.py verify "$out/fixtures"
c++ -O3 -std=c++17 -fPIC -shared -DRR_BENCHMARK ../../../cpp/native/rank_raster.cpp challenge.cpp -o "$out/libraster.dylib"
mkdir "$out/extension"
(cd "$out/extension" && "$ruby_bin" "$study/ext/extconf.rb" && make)
export RANK_RUBY_LIBRARY="$out/libraster.dylib"
export RANK_RUBY_EXTENSION="$out/extension/packed_rank_ext.bundle"
"$ruby_bin" test_extension.rb
python3 run.py --ruby "$ruby_bin" --library "$RANK_RUBY_LIBRARY" --extension "$RANK_RUBY_EXTENSION" \
  --fixtures "$out/fixtures" --out "$out/raw"
python3 analyze.py --raw "$out/raw" --out "$out/tables"
```

The Ruby implementation remains available for research. The local prerelease gem builds from source for a caller who wants to reproduce the extension. [Local package, direct-source examples and installed-consumer checks](package/)
