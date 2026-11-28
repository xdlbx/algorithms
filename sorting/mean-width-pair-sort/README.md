# Mean-Width Pair Sort

[![CC0 1.0 Universal for original work](../exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![Algorithm proofs checked by Lean 4.36.0](../exact-slot-sort/python/paper/badges/lean-4.36.0.svg)](../exact-slot-sort/python/paper/badges/lean-receipt.json) [![Native source tests on six platforms](../exact-slot-sort/python/paper/badges/native-platforms.svg)](../exact-slot-sort/python/release/platforms/matrix.md#mean-width-pair-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only. Established sorts were faster on the public benchmarks.** At CMU PBBS's official small size of 10 million uniform keys, Mean-Width Pair Sort in C++ took 634.36 ms. CMU's radix sort took 50.68 ms on the same Apple M1 Pro, using one worker and copying its result back. [CMU radix implementation](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h) · [Fastest measured alternatives by language](../exact-slot-sort/python/release/alternatives.md#mean-width-pair-sort) · [Paired timings](../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

## What problem does this solve?

A utility analyst combining meter batches may want the observation times in chronological order. If the logger records once in each minute but the second varies, there is one timestamp per 60-second source interval. The sorter can use the observed span and count to choose its own bucket width, even when the meter’s start time and reporting period are absent from the batch.

For `[180, 61, 297, 58, 165]` seconds, the span is 239 seconds. Five timestamps give a fitted width of `(239 // 5) + 1 = 48` seconds anchored at 58. Of five allocated buckets, the first contains 58 and 61, the third contains 165 and 180, and the last contains 297. Reading them in order gives `[58, 61, 165, 180, 297]`. A burst that places three observations in one fitted bucket triggers fallback.

The jitter above is illustrative. The first 65,536 timestamps used from the UCI household electricity data were exactly 60 seconds apart before the benchmark shuffled them. A control that verifies and reconstructs an arithmetic progression can exploit that stronger condition. [UCI source and extraction](../exact-slot-sort/python/benchmarks/fixtures/source/) · [Verified-progression comparisons](../exact-slot-sort/python/benchmarks/strengthened-controls/)

Every line of our original implementation, proof, and paper is free to copy, change, and redistribute, including commercially and without attribution. [Reuse terms](../../README.md#reuse)

This is a sorting algorithm for unsigned 64-bit keys in memory. The scalar API reorders the caller’s keys in place and reports which route ran.

[Paper](Mean-Width-Pair-Sort.pdf) · [Lean proof](MeanWidthPairSort.lean) · [Release decisions](#version-and-installation) · [Usage](#source-and-package-usage)

## Performance comparisons

<!-- readme-comparison:start -->

[![Mean-Width Pair Sort against the fastest measured baseline for each language and input family](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Each cell names the eligible baseline with the smallest median elapsed time and shows the median of its paired time ratios to Mean-Width Pair Sort. The candidate was faster in 7 cells, slower in 69. Controls include library sorts, radix and counting methods where measured. NumPy and Numo round trips include conversion to and from the caller’s container. The papers separately report prebuilt typed arrays.

[Chart values](python/paper/readme-comparison.csv) · [Chart source](../exact-slot-sort/python/paper/build_readme_charts.py) · [Python timings](../exact-slot-sort/python/benchmarks/timings.csv) · [Java timings](../exact-slot-sort/java/benchmarks/timings.csv) · [Rust timings](../exact-slot-sort/rust/benchmarks/timings.csv) · [Ruby timings](../exact-slot-sort/ruby/benchmarks/timings.csv)

<!-- readme-comparison:end -->

Uniform independent values can create a triple very early. A successful scatter also need not improve latency: object allocation, interpreter loops, specialized radix kernels and existing order can dominate. Real measurements in seconds and centivolts show sharply different rankings. Linear successful time and at most n two-record buckets. This trades per-key division for tighter storage. Exact uint64 arithmetic avoids floating-point loss on large-magnitude keys. Native fallback bounds govern off-promise worst-case time.

In the original panel on `trace_seconds` with 65,536 keys, the table compares median nanoseconds per key across five runs on an Apple M1 Pro. “Baseline” means the quickest tested competitor with the same input/output representation in that language. See the paper's language pages and the [full comparison table](python/paper/comparison.csv) for the baseline names, timing ranges and typed-array results.

| Language | This algorithm | Fastest baseline |
| --- | ---: | ---: |
| Python | 126.94 | 55.67 |
| Java | 2.59 | 4.44 |
| Rust | 3.06 | 4.41 |
| Ruby | 180.80 | 90.62 |
| C++ | 2.13 | 4.27 |

### Compiler and language bindings

The optional native **0.1.0 package API** sorted 262,144 shuffled meter timestamps in 28.94 ns/key from a Python list and 63.83 ns/key from a Ruby Array, including validation, conversion, and writeback. That was **2.10×** the speed of the fastest measured Python library control and **1.63×** in Ruby. On duplicate-rich meter voltage, the same ratios fell to **0.74×** and **0.26×**. See the [public package timings](python/benchmarks/native-binding/package-results.md) and the separately measured [native bridge and prepacked inputs](python/benchmarks/native-binding/). The [Python](python/README.md) and [Ruby](ruby/README.md) guides show how to opt in. The default is the pure implementation. On the later 65,536-key comparison, both native wrappers lost to identically converted specialized controls. [Stronger-control study](../exact-slot-sort/python/benchmarks/strengthened-controls/)

A Lean-verified, range-checked reciprocal can reduce the inner bucket calculation to one multiply-high instruction on ARM64. On this CPU it helped some nonbinary strata and lost to the original division on the smaller real clock input. See the [compiler study](cpp/compiler-study/) for the disassembly, all four compilation profiles and an independent libdivide comparison.

### Swift and JavaScript confirmation

The full-strength controls reversed the Swift screening result. JavaScript improved after changing its uint64 representation, then missed the release threshold. Both studies retain their negative results and all eligible comparators.

![Swift and JavaScript screening and confirmation](python/benchmarks/language-expansion/qualification.png)

[Raw observations and fixtures](python/benchmarks/language-expansion/)

### Go performance

Initial and confirmation leads occurred on different workloads and sizes. No matched family and size qualified.

[![Paired timings for the first full Go comparison panel](../exact-slot-sort/go/study/go-sorting-confirmation.png)](../exact-slot-sort/go/study/go-sorting-confirmation.png)

[Study and raw trials](../exact-slot-sort/go/study/)

<!-- public-workloads:start -->

### Published benchmark workloads

[![C++ performance on NASA, PBBS and Sort Benchmark workloads](python/paper/public-workloads.png)](python/paper/public-workloads.png)

Across eleven C++ workload and size combinations, the candidate beat the fastest named external control on median paired time in **0 of 11**. The NASA rows use ten successive official integer-ranking inputs replayed as full sorts in three blocks. PBBS supplies fixed uniform and exponential inputs up to ten million keys. The record rows use three offsets of uniform or skewed 100-byte records and validate every output with upstream valsort. Disk I/O is outside the comparison.

PBBS also tested the same inputs in every language that implements this algorithm, including any available checked native wrappers. Mean-Width additionally has Swift and JavaScript measurements. Across this algorithm’s 24 paired PBBS cases, 0 had a median lead over the fastest external method on each repetition. The five passes at each size reuse the same fixture. The linked data identify the baseline, input representation and runtime.

[Source, protocol and three reproductions](../exact-slot-sort/python/benchmarks/public-workloads/) · [C++ chart values](../exact-slot-sort/python/benchmarks/public-workloads/cpp-summary.csv) · [PBBS comparisons by language](../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv) · [Specialized release workloads](../exact-slot-sort/python/benchmarks/strengthened-controls/)

<!-- public-workloads:end -->

## Source and package usage

Each guide includes a direct-source example, a local package build and runnable tests. All tested implementations retain their source, including those without a release.

| Language | Source | Local package | GitHub dependency |
|---|---|---|---|
| Python | [Example](python/README.md#source-usage) | [Build and use](python/README.md#local-package-usage) | [Pinned installation](python/README.md#install-from-github) |
| Java | [Example](java/README.md#source-usage) | [Build and use](java/README.md#local-package-usage) | [Pinned installation](java/README.md#install-from-github) |
| Rust | [Example](rust/README.md#source-usage) | [Build and use](rust/README.md#local-package-usage) | [Pinned installation](rust/README.md#install-from-github) |
| Ruby | [Example](ruby/README.md#source-usage) | [Build and use](ruby/README.md#local-package-usage) | [Pinned installation](ruby/README.md#install-from-github) |
| C++ | [Example](cpp/README.md#source-usage) | [Build and use](cpp/README.md#local-package-usage) | [Pinned installation](cpp/README.md#install-from-github) |
| JavaScript | [Example](javascript/README.md#source-usage) | [Build and use](javascript/README.md#local-package-usage) | [Pinned installation](javascript/README.md#install-from-github) |
| Swift | [Example](swift/README.md#source-usage) | [Build and use](swift/README.md#local-package-usage) | [Pinned installation](swift/README.md#install-from-github) |
| Go | [Example](go/README.md#source-usage) | [Build and use](go/README.md#local-package-usage) | [Pinned installation](go/README.md#install-from-github) |

## Version and installation

A language release requires a repeatable **10% reduction in elapsed time** against the strongest applicable alternatives on a relevant public workload, with full-output checks and independent confirmation. The tables above retain earlier gains on specialized inputs. A ratio below 1.0x in the decision table favors the control.

| Language | Decision | Public workload evidence |
|---|---|---|
| Python | Research only | Across 4 PBBS comparisons including the native wrapper, the best median fastest-control/candidate time ratio was 0.738x. The public benchmark missed the 10% saving. |
| Java | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.138x. The public benchmark missed the 10% saving. |
| Rust | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.472x. The public benchmark missed the 10% saving. |
| Ruby | Research only | Across 4 PBBS comparisons including the native wrapper, the best median fastest-control/candidate time ratio was 0.952x. The public benchmark missed the 10% saving. |
| C++ | Research only | On eleven C++ public workload/size combinations, 0 beat the fastest measured external control on median paired time. The strongest PBBS ratio was 0.139x. |
| JavaScript | Research only | Across 4 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.173x. The public benchmark missed the 10% saving. |
| Swift | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.095x. The public benchmark missed the 10% saving. |
| Go | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.091x. The public benchmark missed the 10% saving. |

Use the language guides for direct imports, local package builds and tests. To reproduce a research revision, pin its exact Git commit.

[Public benchmark results](../exact-slot-sort/python/benchmarks/public-workloads/) · [Earlier specialized-input results](../exact-slot-sort/python/benchmarks/strengthened-controls/) · [Machine-readable decisions](python/paper/eligibility.json) · [Language coverage](../exact-slot-sort/python/release/language-roster/) · [Python and Ruby runtime modes](../exact-slot-sort/python/benchmarks/runtime-modes/)

## How it works

For n >= 2 let W = floor((max-min)/n) + 1. Compute q(x) = floor((x-min)/W) with unsigned integer arithmetic. Allocate B = q(max)+1 two-record buckets. Emit occupied buckets in order unless a third item hits the same bucket, in which case sort the original by the language fallback.

By construction max-min < nW, so B <= n. When x_i = b+iD+u_i with 0 <= u_i < D and D an unknown positive integer, the span is less than nD and W <= D. Two source indices separated by at least two have keys more than D apart. Thus every permutation succeeds under all offsets, and the complete model sorts arbitrary inputs correctly.

### Missing observations

If **n** observations occupy distinct cells among **n + g** consecutive source cells of width **D**, then **gD ≤ n** guarantees that every permutation takes the fast path. The fitted width can rise to **D + 1**. A triple still cannot fit. The guarantee is sharp across the full family. For every n ≥ 4, take D = 1 and the keys 0, 1, …, n − 2, 2n. One unit over budget, the fitted width is three and the first three keys collide. Both statements are machine checked in the [Lean proof](MeanWidthPairSort.lean).

Exactly at the bound, a shuffled series of 60,000 real meter timestamps with 1,000 observations omitted ran 1.47× as fast as the fastest tested matching baseline in C++ and 1.40× in Rust. Java was within one percent. Python and Ruby lost. Synthetic jitter inputs with the same guarantee completed the fast path and lost in every language. The [five-language companion panel](python/benchmarks/missing-cells/) includes all 900 additional timings and the scalar geometry checks.

## Verification and tests

Verify the proof from this directory with `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true MeanWidthPairSort.lean`. It imports only the standard library. The [recorded audit](python/paper/lean-audit.txt) identifies the foundational axioms. The native ports are tested against independent sorted outputs and checked for consistent fast-path decisions.

[Full-output correctness corpus, commands and per-port results](../exact-slot-sort/python/benchmarks/correctness-corpus/).

[Ruby behavior suite](../exact-slot-sort/ruby/acceptance/) · [Minitest and RSpec coverage](../exact-slot-sort/ruby/test_support/) · [unittest and pytest coverage](../exact-slot-sort/python/benchmarks/python-coverage/) · [Compiled-language coverage](../exact-slot-sort/python/benchmarks/correctness-corpus/compiled-coverage.csv)

## Benchmarks and reproduction

- Benchmark and build instructions are available for [Python](../exact-slot-sort/python/benchmarks/README.md), [Java](../exact-slot-sort/java/benchmarks/README.md), [Rust](../exact-slot-sort/rust/benchmarks/README.md), [Ruby](../exact-slot-sort/ruby/benchmarks/README.md), and [C++](../exact-slot-sort/cpp/benchmarks/README.md). Each benchmark directory retains the original per-trial CSV.
- The [shared fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) rebuilds the common inputs. The [paper generator](../exact-slot-sort/python/paper/build_sort_papers.py) uses the recorded trials and the [editable study text](python/paper/study.json).

### Million-key workloads

The [large-input study](../exact-slot-sort/python/benchmarks/large-inputs/) covers 1,048,576 keys per input in Python, Java, Rust and Ruby. The seven families include real meter voltages, timestamps with jitter, full-width random words, duplicate-heavy unsigned extremes, and order-preserving encodings of signed integers, finite binary64 values and eight-byte ASCII identifiers. The encoded-key timings exclude encoding and decoding. The study checks the native value order independently. The [comparison table](../exact-slot-sort/python/benchmarks/large-inputs/comparison.csv) identifies the fastest measured compatible baseline for every family and language.

## Related work

Toussaint already studied extrema-derived equal-width bucket sorting. We treat this as a verified deterministic two-record specialization and a comparison of integer and dyadic fits. No universal speed or priority claim follows from the benchmark. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).
