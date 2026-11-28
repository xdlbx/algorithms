# Any-Spacing Pair Sort

[![CC0 1.0 Universal for original work](../exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![Algorithm proofs checked by Lean 4.36.0](../exact-slot-sort/python/paper/badges/lean-4.36.0.svg)](../exact-slot-sort/python/paper/badges/lean-receipt.json) [![Native source tests on six platforms](../exact-slot-sort/python/paper/badges/native-platforms.svg)](../exact-slot-sort/python/release/platforms/matrix.md#any-spacing-pair-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On 10 million uniform PBBS keys, C++ Any-Spacing Pair Sort took **647.19&nbsp;ms**. One-worker CMU radix sort was faster at **50.68&nbsp;ms** on Apple M1 Pro, including writeback. [CMU radix implementation](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h) · [Fastest measured alternatives by language](../exact-slot-sort/python/release/alternatives.md#any-spacing-pair-sort) · [Paired timings](../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

## What problem does this solve?

Survey crews take one sample in each five-metre section of a transect. The analyst wants their integer distances in order, although crews submit them at different times.

For `[15, 8, 22, 0, 11]`, four-metre buckets give just one pair, 8 and 11. Reading the buckets in order gives `[0, 8, 11, 15, 22]`. Eight-metre buckets would put 8, 11 and 15 in a single two-key slot.

The generated `nondyadic_triple` inputs exercise this overflow. A bounded bitmap won all 18 fresh Java comparisons on that family. [Bitmap comparison](../exact-slot-sort/python/benchmarks/strengthened-controls/) · [Fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) · [Public PBBS results](../exact-slot-sort/python/benchmarks/public-workloads/pbbs/)

[Paper](Any-Spacing-Pair-Sort.pdf) · [Lean proof](AnySpacingPairSort.lean) · [Language guides](#source-and-package-usage) · [Release decisions](#version-and-installation) · [Free reuse (CC0)](../../README.md#reuse)

## Performance comparisons

<!-- public-workloads:start -->

### Published benchmark workloads

[![C++ performance on NASA, PBBS and Sort Benchmark workloads](python/paper/public-workloads.png)](python/paper/public-workloads.png)

The C++ implementation beat the fastest eligible control in **0 of 11** comparisons on NASA, PBBS and Sort Benchmark. Across 14 paired PBBS cases for this algorithm, no case had a median lead over the fastest eligible external control.

<details>
<summary>Inputs, timing scope and public data</summary>

We replayed ten official NASA integer-ranking inputs as full sorts in three blocks. PBBS supplied uniform and exponential keys up to ten million. The record tests sorted uniform and skewed 100-byte records at three offsets, checking every output with upstream `valsort`. Timings exclude disk I/O. Each PBBS size used five repetitions of the same fixture.

[Source, protocol and three reproductions](../exact-slot-sort/python/benchmarks/public-workloads/) · [C++ chart values](../exact-slot-sort/python/benchmarks/public-workloads/cpp-summary.csv) · [PBBS comparisons by language](../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv) · [Specialized release workloads](../exact-slot-sort/python/benchmarks/strengthened-controls/)

</details>

<!-- public-workloads:end -->

### Original input-family comparisons

<!-- readme-comparison:start -->

[![Any-Spacing Pair Sort against the fastest measured baseline for each language and input family](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Each cell compares the fastest eligible baseline with Any-Spacing Pair Sort. The median paired ratio is baseline time divided by candidate time. Above 1 favors Any-Spacing Pair Sort. Any-Spacing Pair Sort was faster in 15 cells and slower in 61.

[Chart values](python/paper/readme-comparison.csv) · [Chart source](../exact-slot-sort/python/paper/build_readme_charts.py) · [Python timings](../exact-slot-sort/python/benchmarks/timings.csv) · [Java timings](../exact-slot-sort/java/benchmarks/timings.csv) · [Rust timings](../exact-slot-sort/rust/benchmarks/timings.csv) · [Ruby timings](../exact-slot-sort/ruby/benchmarks/timings.csv)

<!-- readme-comparison:end -->

<details>
<summary>65,536-key example · median ns/key</summary>

Median nanoseconds per key across five Apple M1 Pro runs on `nondyadic_triple`. Each baseline used the same input and output representation. [Full table and baseline names](python/paper/comparison.csv)

| Language | This algorithm | Fastest baseline |
| --- | ---: | ---: |
| Python | 159.97 | 62.26 |
| Java | 6.42 | 7.74 |
| Rust | 6.60 | 5.72 |
| Ruby | 272.69 | 106.66 |
| C++ | 5.77 | 7.06 |

</details>

### Go performance

On 4,096 jittered width-five keys an initial 24% saving disappeared against a bounded presence bitmap. The bitmap won on all 24 fresh inputs with duplicate detection and general fallback included.

[![Paired timings for the first full Go comparison panel](../exact-slot-sort/go/study/go-sorting-confirmation.png)](../exact-slot-sort/go/study/go-sorting-confirmation.png)

[Study and raw trials](../exact-slot-sort/go/study/) · [Independent bitmap challenge](go/challenge/)

## Source and package usage

The scalar API sorts unsigned 64-bit keys in place and reports the route taken.

[Python](python/README.md) · [Java](java/README.md) · [Rust](rust/README.md) · [Ruby](ruby/README.md) · [C++](cpp/README.md) · [Go](go/README.md)

<details>
<summary>Jump directly to source, local packages or pinned GitHub installs</summary>

| Language | Source | Local package | GitHub dependency |
|---|---|---|---|
| Python | [Example](python/README.md#source-usage) | [Build and use](python/README.md#local-package-usage) | [Pinned installation](python/README.md#install-from-github) |
| Java | [Example](java/README.md#source-usage) | [Build and use](java/README.md#local-package-usage) | [Pinned installation](java/README.md#install-from-github) |
| Rust | [Example](rust/README.md#source-usage) | [Build and use](rust/README.md#local-package-usage) | [Pinned installation](rust/README.md#install-from-github) |
| Ruby | [Example](ruby/README.md#source-usage) | [Build and use](ruby/README.md#local-package-usage) | [Pinned installation](ruby/README.md#install-from-github) |
| C++ | [Example](cpp/README.md#source-usage) | [Build and use](cpp/README.md#local-package-usage) | [Pinned installation](cpp/README.md#install-from-github) |
| Go | [Example](go/README.md#source-usage) | [Build and use](go/README.md#local-package-usage) | [Pinned installation](go/README.md#install-from-github) |

</details>

## Version and installation

All implementations are research-only. Releasing one requires at least 10% less elapsed time against the strongest applicable controls on a relevant public workload, with correct output and independent confirmation.

<details>
<summary>Decision and evidence for each language</summary>

A control-time/candidate-time ratio below 1 favors the control.

| Language | Decision | Public workload evidence |
|---|---|---|
| Python | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.314x. The public benchmark missed the 10% saving. |
| Java | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.137x. The public benchmark missed the 10% saving. |
| Rust | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.461x. The public benchmark missed the 10% saving. |
| Ruby | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.913x. The public benchmark missed the 10% saving. |
| C++ | Research only | On eleven C++ public workload/size combinations, 0 beat the fastest measured external control on median paired time. The strongest PBBS ratio was 0.142x. |
| Go | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.092x. The public benchmark missed the 10% saving. |

[Public benchmark results](../exact-slot-sort/python/benchmarks/public-workloads/) · [Earlier specialized-input results](../exact-slot-sort/python/benchmarks/strengthened-controls/) · [Machine-readable decisions](python/paper/eligibility.json) · [Language coverage](../exact-slot-sort/python/release/language-roster/) · [Python and Ruby runtime modes](../exact-slot-sort/python/benchmarks/runtime-modes/)

</details>

## How it works

Round the fitted width down to a power of two. Keep up to two keys per bucket. Up to 2n + 1 buckets may be needed, so accepting more inputs can cost extra scanning time.

<details>
<summary>Bucket calculation, acceptance guarantee and cost</summary>

Set A = floor((max-min)/n) + 1 and take W to be the largest power of two at most A. Use q(x) = floor(x/W) - floor(min/W), implemented with two shifts. Give each of B = q(max)+1 cells two slots. A third record triggers fallback; otherwise emit singleton keys and sorted pairs.

Assume x_i = b + i D + u_i, with integer D > 0, b >= 0 and 0 <= u_i < D, in any permutation. The span is below nD, so W <= A <= D. For j >= i+2, x_j-x_i >= D+1, too far for one width-W cell. No cell can receive three records. The executable Lean model checks the actual fitted minimum and maximum. For arbitrary inputs B <= 2n+1.

The theorem promises acceptance. Allocating and scanning extra buckets can make this implementation slower than a compact grid or radix sort. Independently sampled keys and multiple records per source interval have no general guarantee. Linear time on the promised family, O(n) auxiliary storage, and at most 2n+1 two-record buckets. Accepted inputs can be much broader than the promise. Rejection adds at most linear work to the fallback. The factor of two concerns available buckets, not whole-program memory.

</details>

## Verification and tests

Run `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true AnySpacingPairSort.lean` here to check the mathematical model. The ports were tested against independently sorted output. [Lean audit](python/paper/lean-audit.txt) · [Full-output correctness corpus, commands and per-port results](../exact-slot-sort/python/benchmarks/correctness-corpus/)

<details>
<summary>Behavior suites and coverage</summary>

[Ruby behavior suite](../exact-slot-sort/ruby/acceptance/) · [Minitest and RSpec coverage](../exact-slot-sort/ruby/test_support/) · [unittest and pytest coverage](../exact-slot-sort/python/benchmarks/python-coverage/) · [Compiled-language coverage](../exact-slot-sort/python/benchmarks/correctness-corpus/compiled-coverage.csv)

</details>

## Benchmarks and reproduction

[Python](../exact-slot-sort/python/benchmarks/README.md) · [Java](../exact-slot-sort/java/benchmarks/README.md) · [Rust](../exact-slot-sort/rust/benchmarks/README.md) · [Ruby](../exact-slot-sort/ruby/benchmarks/README.md) · [C++](../exact-slot-sort/cpp/benchmarks/README.md)

[Generate inputs](../exact-slot-sort/python/benchmarks/fixtures/generate.py) · [Build the paper](../exact-slot-sort/python/paper/build_sort_papers.py) · [Edit the study text](python/paper/study.json)

### Million-key workloads

<details>
<summary>Families, key encodings and measured times</summary>

The [large-input study](../exact-slot-sort/python/benchmarks/large-inputs/) covers 1,048,576 keys per input in Python, Java, Rust and Ruby. The seven families include real meter voltages, timestamps with jitter, full-width random words, duplicate-heavy unsigned extremes, and order-preserving encodings of signed integers, finite binary64 values and eight-byte ASCII identifiers. The encoded-key timings exclude encoding and decoding. The study checks the native value order independently. The [comparison table](../exact-slot-sort/python/benchmarks/large-inputs/comparison.csv) identifies the fastest measured compatible baseline for every family and language.

</details>

## Related work

Bucket sorting with a constant load has classical linear work. Here the fitted shift ensures the load bound for an unknown integer spacing and arbitrary phase, with no training or supplied period. We found earlier equal-bucket and interpolation methods; priority for the underlying scheme is unestablished. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).
