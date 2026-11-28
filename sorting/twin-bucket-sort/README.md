# Twin-Bucket Sort

[![CC0 1.0 Universal for original work](../exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![Algorithm proofs checked by Lean 4.36.0](../exact-slot-sort/python/paper/badges/lean-4.36.0.svg)](../exact-slot-sort/python/paper/badges/lean-receipt.json) [![Native source tests on six platforms](../exact-slot-sort/python/paper/badges/native-platforms.svg)](../exact-slot-sort/python/release/platforms/matrix.md#twin-bucket-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On 10 million uniform PBBS keys, C++ Twin-Bucket Sort took **636.22&nbsp;ms**. One-worker CMU radix sort was faster at **50.68&nbsp;ms** on Apple M1 Pro, including writeback. [CMU radix implementation](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h) · [Fastest measured alternatives by language](../exact-slot-sort/python/release/alternatives.md#twin-bucket-sort) · [Paired timings](../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

## What problem does this solve?

An audio editor needs the peaks from parallel analysis frames in playback order. Trimming a clip shifts the frames relative to the original sample grid.

With 8-sample frames starting at sample 4, the peaks `[42, 14, 30, 10, 46, 24]` land in three pairs on the unshifted grid. Ordering each pair gives `[10, 14, 24, 30, 42, 46]`. Any number of pairs is allowed. A third peak in one slot triggers fallback.

The generated `half_shift` inputs model the frame offset. PBBS also tests uniform and skewed integers. [Fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) · [Public PBBS results](../exact-slot-sort/python/benchmarks/public-workloads/pbbs/)

[Paper](Twin-Bucket-Sort.pdf) · [Lean proof](TwinBucketSort.lean) · [Language guides](#source-and-package-usage) · [Release decisions](#version-and-installation) · [Free reuse (CC0)](../../README.md#reuse)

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

[![Twin-Bucket Sort against the fastest measured baseline for each language and input family](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Each cell compares the fastest eligible baseline with Twin-Bucket Sort. The median paired ratio is baseline time divided by candidate time. Above 1 favors Twin-Bucket Sort. Twin-Bucket Sort was faster in 14 cells and slower in 62.

[Chart values](python/paper/readme-comparison.csv) · [Chart source](../exact-slot-sort/python/paper/build_readme_charts.py) · [Python timings](../exact-slot-sort/python/benchmarks/timings.csv) · [Java timings](../exact-slot-sort/java/benchmarks/timings.csv) · [Rust timings](../exact-slot-sort/rust/benchmarks/timings.csv) · [Ruby timings](../exact-slot-sort/ruby/benchmarks/timings.csv)

<!-- readme-comparison:end -->

<details>
<summary>65,536-key example · median ns/key</summary>

Median nanoseconds per key across five Apple M1 Pro runs on `half_shift`. Each baseline used the same input and output representation. [Full table and baseline names](python/paper/comparison.csv)

| Language | This algorithm | Fastest baseline |
| --- | ---: | ---: |
| Python | 166.56 | 66.29 |
| Java | 9.29 | 8.03 |
| Rust | 7.46 | 6.47 |
| Ruby | 296.45 | 107.04 |
| C++ | 6.88 | 7.20 |

</details>

### Go performance

One 4,096-key two-spill workload passed the first screen. None of the 18 confirmation cells met the rule.

[![Paired timings for the first full Go comparison panel](../exact-slot-sort/go/study/go-sorting-confirmation.png)](../exact-slot-sort/go/study/go-sorting-confirmation.png)

[Study and raw trials](../exact-slot-sort/go/study/)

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
| Python | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.316x. The public benchmark missed the 10% saving. |
| Java | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.137x. The public benchmark missed the 10% saving. |
| Rust | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.463x. The public benchmark missed the 10% saving. |
| Ruby | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.963x. The public benchmark missed the 10% saving. |
| C++ | Research only | On eleven C++ public workload/size combinations, 0 beat the fastest measured external control on median paired time. The strongest PBBS ratio was 0.142x. |
| Go | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.093x. The public benchmark missed the 10% saving. |

[Public benchmark results](../exact-slot-sort/python/benchmarks/public-workloads/) · [Earlier specialized-input results](../exact-slot-sort/python/benchmarks/strengthened-controls/) · [Machine-readable decisions](python/paper/eligibility.json) · [Language coverage](../exact-slot-sort/python/release/language-roster/) · [Python and Ruby runtime modes](../exact-slot-sort/python/benchmarks/runtime-modes/)

</details>

## How it works

Round the fitted width up to a power of two. Keep up to two keys per bucket and compare each pair at output. An accepted placement uses at most n + 1 buckets.

<details>
<summary>Bucket calculation, acceptance guarantee and cost</summary>

For n >= 2 use s = bit_length((max-min) // n). Address q(x) = (x >> s) - (min >> s). Allocate B = q(max) + 1 buckets. Each bucket can hold two keys. A third insertion into the same bucket triggers native sorting of the original; otherwise scan the buckets and order each pair.

Every permutation of one jittered key per consecutive cell of power-of-two width D is accepted for n >= 4, with any common translation that keeps keys in range. The span recovers D. Two keys whose source indices differ by at least two are more than D units apart, so they cannot collide in the same width-D cell. At most n + 1 physical buckets are required.

Upper rounding can make a fitted bucket wider than a nonbinary source interval. A triple can then force fallback. Deciding when the additional scan and larger two-record table pay off is a hardware and runtime question. With constant capacity, a successful attempt has O(n+B) time and O(B) auxiliary memory. B <= n+1. A failed attempt adds O(n) work to fallback. The C++ structure uses two words and an occupancy byte per physical bucket, excluding overhead.

</details>

## Verification and tests

Run `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true TwinBucketSort.lean` here to check the mathematical model. The ports were tested against independently sorted output. [Lean audit](python/paper/lean-audit.txt) · [Full-output correctness corpus, commands and per-port results](../exact-slot-sort/python/benchmarks/correctness-corpus/)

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

This is fixed-capacity distribution sorting. Previous interpolation and learned sorters already distribute numerical keys to ordered buckets. The contribution is an explicit phase-robust input family, a verified finite-space bound, and a five-language cost comparison. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).
