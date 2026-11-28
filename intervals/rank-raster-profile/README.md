# Rank Raster Profile

[![CC0 1.0 Universal for original work](../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![Algorithm proofs checked by Lean 4.36.0](../../sorting/exact-slot-sort/python/paper/badges/lean-4.36.0.svg)](../../sorting/exact-slot-sort/python/paper/badges/lean-receipt.json) [![Latest native tests of the released C++ and Rust packages](https://github.com/xdlbx/algorithms/actions/workflows/rank-raster-platforms.yml/badge.svg?branch=research%2Fplatform-checks)](https://github.com/xdlbx/algorithms/actions/workflows/rank-raster-platforms.yml?query=branch%3Aresearch%2Fplatform-checks) [![Native source tests on six platforms](../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../sorting/exact-slot-sort/python/release/platforms/matrix.md#rank-raster-profile)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Choose the published port by grid width and CPU.** On Apple M1 Pro with 32,768 NYC yellow-taxi pickups per date, C++ at 300 seconds saved 12.5–16.8% and Rust at 60 seconds saved 25.9–29.0% across the four paired medians against the fastest independent controls. With 4,096 green-taxi pickups, Rust won all 32 date/worker comparisons and C++ lost all 32. Neither met the rule on Linux x86-64. Java, Python and Ruby remain research implementations.
>
> [C++ histogram](python/benchmarks/native/refined.hpp#L31) · [C++ timings](python/benchmarks/native/packaged-reattest/results/summary.csv) · [Rust histogram](python/benchmarks/rust-study/literal-stream-challenge/control.rs#L31) · [Rust timings](python/benchmarks/rust-study/literal-stream-challenge/results/summary.csv) · [C++ green taxi](python/benchmarks/green-taxi-transfer/results/summary.csv) · [Rust green taxi](python/benchmarks/green-taxi-transfer/explicit-rust/results/summary.csv) · [Linux x86-64](python/benchmarks/linux-x86/summary.csv)
<!-- /performance-verdict -->

Every line of our original implementation, proof, and paper is free to copy, change, and redistribute, including commercially and without attribution. [Reuse terms](../../README.md#reuse)

## What problem does this solve?

A dashboard analyst comparing traffic bursts across days can ask how much a reported peak changes when the reporting minute starts a second earlier or later. Give the algorithm sorted integer event timestamps and a bin width. For a width of `w` ticks, it tries offsets 0 through `w−1`. At each offset it shifts every boundary together, finds the busiest nonoverlapping bin, and counts that offset toward the corresponding peak. A timestamp on a boundary belongs to the bin starting there.

With pickups at seconds `[59, 60, 61]` and width 60, the output is `[(2, 2), (3, 58)]`. At offset 0, second 59 falls in `[0, 60)` and the other two in `[60, 120)`. Offset 1 also splits the three. The other 58 offsets keep them together. Thus a capacity of two works for exactly two alignments. A fixed wall-clock report uses just offset 0. Scanning rolling 60-second windows gives a maximum of three but omits the alignment counts.

The NYC study applies this calculation to recorded pickup times. It measures completed samples of 32,768 yellow-taxi pickups per date and separately tests 4,096 green-taxi pickups per date at lower event density. Pickup timestamps may repeat within the same second. Those details affect the cost of scanning a dense timeline. The returned counts describe the recorded sample. Forecasting future ridership is a separate task. [TLC trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [Yellow-taxi samples](python/benchmarks/corpus/) · [Green-taxi samples](python/benchmarks/green-taxi-transfer/)

[Paper](Rank-Raster-Profile.pdf) · [Lean proof](RankRasterProfile.lean) · [Release decisions](#version-and-installation) · [Usage](#source-and-package-usage)

## Performance comparisons

On Apple M1 Pro with 32,768 yellow-taxi pickups per date, C++ qualified at 300 seconds and Rust at 60 seconds. In the final fixed-loop comparisons the shipped packages used 12.5% to 16.8% less median elapsed time in C++ and 25.9% to 29.0% less in Rust. Python, Ruby and Java remain research-only.

[![Paired confirmation speedups by language and case](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Each cell is the lower confirmation-worker median of fastest competing time divided by candidate time on the same inputs. Above 1.00× favors the candidate. The chart conservatively includes the original and subsequent package or competitor checks. A release also requires every paired date to favor the candidate and median elapsed time to fall by at least 10% in both arms. [Chart values and all runtime rows](python/paper/comparisons.csv)

[Public fixtures and three oracles](python/benchmarks/corpus/) · [C++ and Java controls](python/benchmarks/native/) · [Rust crate trials](python/benchmarks/rust-study/) · [Final Rust fixed-loop challenge](python/benchmarks/rust-study/literal-stream-challenge/) · [Python and Ruby bindings](python/benchmarks/bindings/)

### Hardware and workload transfer

The same Rust crate also won all 16 green-taxi dates in both workers on M1 Pro. With 4,096 pickups per date and the additional hand-unrolled controls, median time fell 16.4% to 19.5%. C++ lost all 32 green-taxi comparisons. On Linux x86-64, C++ won 11 of 32 yellow-taxi comparisons and Rust won 24 of 32. Both missed the rule on AMD EPYC and Intel Xeon. Each architecture measured the same package source.

[![Median elapsed-time changes by processor and input](python/paper/transfer-comparison.png)](python/paper/transfer-comparison.png)

[Green-taxi recipes and results](python/benchmarks/green-taxi-transfer/) · [Linux hardware and all timing data](python/benchmarks/linux-x86/) · [Chart values](python/paper/transfer-comparison.csv)

### Ruby packed timestamps and ordinary Arrays

Through a CRuby C extension, Rank Raster's complete packed-String call under YJIT used 16.9–21.2% less median time than the Fiddle call to the identical kernel on a one-minute taxi grid. Against the quickest independent method, an eight-stream histogram with a scalar prefix sum, Rank Raster won 25/32 and saved 1.9–6.2% at the four medians. Starting with ordinary Ruby Arrays it won 8/32. The preregistered packed-String test missed the 10% release rule. [Ruby study and all six runtime/input combinations](ruby/benchmarks/packed-60/) · [Local research gem](ruby/benchmarks/packed-60/package/)

[![Same-kernel Ruby binding savings and algorithm comparisons on one-minute taxi windows](ruby/benchmarks/packed-60/comparison.png)](ruby/benchmarks/packed-60/)

### Python lists with and without a JIT

The original two-date PyPy result was tested on 16 new yellow-taxi dates at a fixed 900-second width. With its JIT enabled, PyPy beat the previously used frequency histogram in 30 of 32 comparisons. Two simpler Python counters were faster on every date in both workers. Rank Raster took 11.7–18.2% more median time than the fastest independent method, even though the JIT made the same source about 28–30 times as fast as running with the JIT disabled. The Python release remains withheld. [Methods, independent competitors and raw measurements](python/benchmarks/pypy-900/)

[![Rank Raster compared with the fastest Python-source and full-panel implementations under three runtime modes](python/benchmarks/pypy-900/comparison.png)](python/benchmarks/pypy-900/)

## Source and package usage

| Language | Direct source | Package | GitHub dependency |
|---|---|---|---|
| Python | [Source and tests](python/README.md#source-usage) | [Local installation](python/README.md#local-package-usage) | [Pinned installation](python/README.md#install-from-github) |
| Java | [Source and tests](java/README.md#source-usage) | [Local installation](java/README.md#local-package-usage) | [Pinned installation](java/README.md#install-from-github) |
| Rust | [Source and tests](rust/README.md#source-usage) | [Local installation](rust/README.md#local-package-usage) | [Pinned installation](rust/README.md#install-from-github) |
| Ruby | [Source and tests](ruby/README.md#source-usage) | [Local installation](ruby/README.md#local-package-usage) | [Pinned installation](ruby/README.md#install-from-github) |
| C++ | [Source and tests](cpp/README.md#source-usage) | [Local installation](cpp/README.md#local-package-usage) | [Pinned installation](cpp/README.md#install-from-github) |

## Version and installation

| Language | Release | Decision |
|---|---|---|
| Python | Research only | Neither the pure Python function nor its native binding passed a width and representation across both workers. Packed native won 84 of 128 measured date/width races. |
| Java | Research only | The first panel favored Java at three widths. Hand-unrolled four- and eight-stream histograms erased the advantage at every width. |
| Rust | [v0.1.0](https://github.com/xdlbx/algorithms/releases/tag/rank-raster-profile-rust-v0.1.0) | Qualified at 60 seconds on Apple M1 Pro after a separate hand-unrolled 4/8/16-stream Rust challenge. The standalone crate lost one date at 300 seconds. Earlier panels excluded 900 and 3,600 seconds. |
| Ruby | Research only | Neither the pure Ruby method nor its native binding passed a width and representation across both workers. Packed native won 60 of 128 measured date/width races. |
| C++ | [v0.1.0](https://github.com/xdlbx/algorithms/releases/tag/rank-raster-profile-cpp-v0.1.0) | Qualified at 300 seconds on Apple M1 Pro. The checked package missed the rule at 60 and 3,600 seconds. A prior fixed-loop comparison excluded 900 seconds. |

Independent algorithms determine the release gate. Timing tables retain same-algorithm implementation variants, including those faster than the selected implementation. Each released language uses its own annotated tag and checked offline ZIP. Unreleased revisions can be pinned by full Git commit. [Machine-readable eligibility](python/paper/eligibility.json)

## How it works

Translate by the first tick. At site x-first+1, store the one-based index i of each event in input order. The final write at a populated site is its cumulative count. A prefix maximum fills the zeros. Arrange the cumulative counts in rows of width w, with an initial zero row and a tail padded by n. Column p contains the cumulative counts at consecutive boundaries of a grid with phase p. Take adjacent row differences, then the maximum per column, then tally the maxima.

At width 3, events [0, 0, 1, 3] have two observations through time 0, three through 1 and 2, and four through 3. Differences of those cumulative counts give the peak histogram [(2,1),(3,2)], representing three clock origins.

For coordinate span S, the dense route takes O(n+S+w) time and O(S+w+M) scratch space, where M is the largest peak used to size the output histogram. It matches the asymptotic bound of a conventional frequency histogram followed by a prefix sum. The difference is the memory access at duplicate ticks. A rank store has no dependence on an earlier value at that address. The measured narrow-vector implementation handles up to 65,535 keys per 16-bit rank field; larger inputs use wider fields. The C++ compact-cluster shortcut can allocate O(n) counters. Sparse fallbacks avoid storage proportional to enormous time gaps; consult the language guide for the selected route.

### Transfer to stable merging

A second study used opposing ranks to stably merge two sorted streams of keys and payloads. It compared three rank methods with seven independent rivals, including libc++ std::merge and galloping. Rank scatter won 13 of 32 taxi comparisons and took 1.013 times the fastest control at the median. On million-key random and exponential inputs from the PBBS generators, split into two sorted halves, it took 1.180 and 1.994 times the control time. This transfer produced no sorting release. [Inputs, stable-merge controls and raw measurements](python/benchmarks/stable-merge-transfer/)

## Verification and tests

The Rust layout rounds the input span up far enough to include the last strict-prefix address. Five additional Lean theorems connect the native word arithmetic and power-of-two mask to the original peak proof. On the exact tagged code, 7,128 boundary cases matched a wide-integer oracle. Removing one cell of padding in a temporary build produced a wrong peak even for `[0, 1]`. [Rust allocation proof and regression experiment](python/benchmarks/native-layout/)

From this directory run `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true RankRasterProfile.lean`. The language guides contain runnable tests. The Python and Ruby modules reached 100% of measured executable lines and branches, with Minitest and RSpec each instrumented independently. The native kernels have separate differential tests. [Coverage counts](python/paper/test-coverage.csv) · [Reproduce the coverage runs](../../sorting/exact-slot-sort/python/paper/INTERVAL-TESTS.md). The exact mathematical result and the empirical performance decision have separate evidence. [Lean dependency audit](python/paper/lean-audit.txt)

## Benchmarks and reproduction

February and October 2019 taxi data informed implementation development. Timed qualification used different dates in April and November. In each month we selected the earliest 32,768 civil-second pickups starting at 07:00 on days 02, 05, 08, 11, 14, 17, 20 and 23. Query widths were 60, 300, 900 and 3,600 seconds. Repeated timestamps were retained. All 64 public answers matched an event sweep, independent capacity-interval union and exhaustive physical-bin evaluation.

The Python and Ruby experiments timed native and managed entry points on ordinary arrays and prepacked buffers. Both primary runtimes ran two workers on every public date. PyPy, Cython, YJIT, ZJIT and JRuby received a smaller diagnostic panel. Only the two full primary panels can support a Python or Ruby release from this study. Real input conversion, return conversion, result allocation and foreign-call overhead are included.

[Public fixtures and three oracles](python/benchmarks/corpus/) · [C++ and Java controls](python/benchmarks/native/) · [Rust crate trials](python/benchmarks/rust-study/) · [Final Rust fixed-loop challenge](python/benchmarks/rust-study/literal-stream-challenge/) · [Python and Ruby bindings](python/benchmarks/bindings/) · [Paper and figure builder](../../sorting/exact-slot-sort/python/paper/build_interval_studies.py)

## Related work

Prefix scans, empirical cumulative distributions, direct-address tables and SIMD scans are established techniques. A right insertion point also yields the cumulative count and is timed in our NumPy panel. Bose et al. studied translating grids to optimize threshold occupancy. We claim an exact application and measured implementation result for dense repeated integer times. Neither these experiments nor the prior-art search establishes a first discovery or a speed advantage for all event streams.

[NYC TLC, provider-submitted trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [Blelloch (1990), Prefix Sums and Their Applications](https://www.cs.cmu.edu/~guyb/papers/Ble93.pdf) · [Arm ACLE, Advanced SIMD intrinsics](https://arm-software.github.io/acle/neon_intrinsics/advsimd.html) · [Scott (1985), Averaged Shifted Histograms](https://doi.org/10.1214/aos/1176349654) · [Naus (1965), the largest cluster of points on a line](https://doi.org/10.1080/01621459.1965.10480810) · [NumPy, searchsorted and right insertion points](https://numpy.org/doc/stable/reference/generated/numpy.searchsorted.html) · [Bose et al., Translating a Regular Grid over a Point Set](https://cglab.ca/~morin/publications/facility/placement-cgta.pdf)
