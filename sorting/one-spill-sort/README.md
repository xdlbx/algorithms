# One-Spill Sort

[![CC0 1.0 Universal for original work](../exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![Algorithm proofs checked by Lean 4.36.0](../exact-slot-sort/python/paper/badges/lean-4.36.0.svg)](../exact-slot-sort/python/paper/badges/lean-receipt.json) [![Native source tests on six platforms](../exact-slot-sort/python/paper/badges/native-platforms.svg)](../exact-slot-sort/python/release/platforms/matrix.md#one-spill-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On 10 million uniform PBBS keys, C++ One-Spill Sort took **638.67&nbsp;ms**. One-worker CMU radix sort was faster at **50.68&nbsp;ms** on Apple M1 Pro, including writeback. [CMU radix implementation](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h) · [Fastest measured alternatives by language](../exact-slot-sort/python/release/alternatives.md#one-spill-sort) · [Paired timings](../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

## What problem does this solve?

A logger captures one timestamp per 8-tick interval. A late capture lands in the following interval. The analyst still needs every timestamp in chronological order.

In `[27, 3, 18, 17]`, slot 8–15 is empty and slot 16–23 contains 18 and 17. Sorting that pair and skipping the hole gives `[3, 17, 18, 27]`. A second collision sends the original batch to the fallback sort.

Generated `one_late` and `two_late` inputs exercise repair and fallback. PBBS also tests uniform and skewed integers. [Fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) · [Public PBBS results](../exact-slot-sort/python/benchmarks/public-workloads/pbbs/)

[Paper](One-Spill-Sort.pdf) · [Lean proof](OneSpillSort.lean) · [Language guides](#source-and-package-usage) · [Release decisions](#version-and-installation) · [Free reuse (CC0)](../../README.md#reuse)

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

[![One-Spill Sort against the fastest measured baseline for each language and input family](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Each cell compares the fastest eligible baseline with One-Spill Sort. The median paired ratio is baseline time divided by candidate time. Above 1 favors One-Spill Sort. One-Spill Sort was faster in 11 cells and slower in 65.

[Chart values](python/paper/readme-comparison.csv) · [Chart source](../exact-slot-sort/python/paper/build_readme_charts.py) · [Python timings](../exact-slot-sort/python/benchmarks/timings.csv) · [Java timings](../exact-slot-sort/java/benchmarks/timings.csv) · [Rust timings](../exact-slot-sort/rust/benchmarks/timings.csv) · [Ruby timings](../exact-slot-sort/ruby/benchmarks/timings.csv)

<!-- readme-comparison:end -->

<details>
<summary>65,536-key example · median ns/key</summary>

Median nanoseconds per key across five Apple M1 Pro runs on `one_late`. Each baseline used the same input and output representation. [Full table and baseline names](python/paper/comparison.csv)

| Language | This algorithm | Fastest baseline |
| --- | ---: | ---: |
| Python | 93.44 | 63.42 |
| Java | 1.99 | 4.29 |
| Rust | 1.84 | 3.78 |
| Ruby | 141.62 | 109.77 |
| C++ | 1.62 | 4.01 |

</details>

### Go performance

No Go cell passed the paired time and consistency criteria in either the 44-cell initial study or the 18-cell independent panel.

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
| Python | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.327x. The public benchmark missed the 10% saving. |
| Java | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.138x. The public benchmark missed the 10% saving. |
| Rust | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.485x. The public benchmark missed the 10% saving. |
| Ruby | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.981x. The public benchmark missed the 10% saving. |
| C++ | Research only | On eleven C++ public workload/size combinations, 0 beat the fastest measured external control on median paired time. The strongest PBBS ratio was 0.142x. |
| Go | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.092x. The public benchmark missed the 10% saving. |

[Public benchmark results](../exact-slot-sort/python/benchmarks/public-workloads/) · [Earlier specialized-input results](../exact-slot-sort/python/benchmarks/strengthened-controls/) · [Machine-readable decisions](python/paper/eligibility.json) · [Language coverage](../exact-slot-sort/python/release/language-roster/) · [Python and Ruby runtime modes](../exact-slot-sort/python/benchmarks/runtime-modes/)

</details>

## How it works

Fit one slot per predicted rank and reserve one extra key. A second collision triggers fallback. Successful placement takes linear time and one extra spill slot beyond the primary table.

<details>
<summary>Bucket calculation, acceptance guarantee and cost</summary>

For n >= 2, set s = bit_length((max-min) // n) and q(x) = (x >> s) - (min >> s). Require q(max) = n - 1. Record the first key in each slot and one overflow key with its slot. A second overflow triggers fallback on the untouched original. With one overflow, skip the sole empty slot and emit the two keys of the double slot in sorted order.

After the endpoint guard passes, the fast path succeeds exactly when all ranks are in bounds and at least n - 1 different ranks occur. A single doubled bucket can contain equal keys. The Lean reference returns a sorted permutation for arbitrary inputs. Two bulk-copy decompositions in the original native design are equivalent to the cell scan.

A bounded repair is useful for isolated defects. It offers little help when many independently jittered keys cross a fixed grid boundary. For n >= 4 and binary width D >= 2, after half-cell translation with independent uniform within-cell residuals, the exact acceptance probability is (1 + choose(n-1,2)) / 2^(n-1). The success path takes linear time, n primary key slots, occupancy and constant spill storage. The cost is linear plus the chosen fallback on rejection. The theoretical model counts keys; allocator overhead and object representations differ by language.

</details>

## Verification and tests

Run `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true OneSpillSort.lean` here to check the mathematical model. The ports were tested against independently sorted output. [Lean audit](python/paper/lean-audit.txt) · [Full-output correctness corpus, commands and per-port results](../exact-slot-sort/python/benchmarks/correctness-corpus/)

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

Predicted positions and collision handlers are established. This experiment isolates a single-spill policy; it measures its benefit against a matched bucket sorter as well as mature library implementations. It also records the cost when the constructed input exceeds the budget by exactly one. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).
