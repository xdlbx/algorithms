# Exact Slot Sort

[![CC0 1.0 Universal for original work](python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![Algorithm proofs checked by Lean 4.36.0](python/paper/badges/lean-4.36.0.svg)](python/paper/badges/lean-receipt.json) [![Native source tests on six platforms](python/paper/badges/native-platforms.svg)](python/release/platforms/matrix.md#exact-slot-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On 10 million uniform PBBS keys, C++ Exact Slot Sort took **633.64&nbsp;ms**. One-worker CMU radix sort was faster at **50.68&nbsp;ms** on Apple M1 Pro, including writeback. [CMU radix implementation](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h) · [Fastest measured alternatives by language](python/release/alternatives.md#exact-slot-sort) · [Paired timings](python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

## What problem does this solve?

A file comparison tool can scan consecutive 8-byte blocks in parallel. One offset per changed block can arrive out of order. Can those offsets be put straight into file order?

Worker results `[27, 3, 17, 12]` land in four different slots, numbered `[3, 0, 2, 1]`. Reading the slots gives `[3, 12, 17, 27]`. A missing block can leave a hole or cause a collision, triggering the fallback sort.

The generated `aligned_jitter` inputs exercise this one-offset-per-block pattern. PBBS tests uniform and skewed integers. [Fixture generator](python/benchmarks/fixtures/generate.py) · [Public PBBS results](python/benchmarks/public-workloads/pbbs/)

[Paper](Exact-Slot-Sort.pdf) · [Lean proof](ExactSlotSort.lean) · [Language guides](#source-and-package-usage) · [Release decisions](#version-and-installation) · [Free reuse (CC0)](../../README.md#reuse)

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

[![Exact Slot Sort against the fastest measured baseline for each language and input family](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Each cell compares the fastest eligible baseline with Exact Slot Sort. The median paired ratio is baseline time divided by candidate time. Above 1 favors Exact Slot Sort. Exact Slot Sort was faster in 9 cells and slower in 67.

[Chart values](python/paper/readme-comparison.csv) · [Chart source](python/paper/build_readme_charts.py) · [Python timings](python/benchmarks/timings.csv) · [Java timings](java/benchmarks/timings.csv) · [Rust timings](rust/benchmarks/timings.csv) · [Ruby timings](ruby/benchmarks/timings.csv)

<!-- readme-comparison:end -->

<details>
<summary>65,536-key example · median ns/key</summary>

Median nanoseconds per key across five Apple M1 Pro runs on `aligned_jitter`. Each baseline used the same input and output representation. [Full table and baseline names](python/paper/comparison.csv)

| Language | This algorithm | Fastest baseline |
| --- | ---: | ---: |
| Python | 94.25 | 62.70 |
| Java | 1.97 | 4.30 |
| Rust | 1.97 | 3.89 |
| Ruby | 144.32 | 110.02 |
| C++ | 1.86 | 4.16 |

</details>

### Go performance

No Go cell passed the paired time and consistency criteria in either the 44-cell initial study or the 18-cell independent panel.

[![Paired timings for the first full Go comparison panel](go/study/go-sorting-confirmation.png)](go/study/go-sorting-confirmation.png)

[Study and raw trials](go/study/)

### C# performance

The .NET 10 JIT took **10.20–14.03 times** the fastest independent sort on the two uniform million-key PBBS inputs. The fit found a collision on the scaled input and rejected the range on the held-out window. On constructed inputs with exactly one key per dyadic slot and jitter inside each slot, Exact Slot Sort won 11 of 12 worker comparisons across .NET 10 JIT, .NET 11 JIT and .NET 10 Native AOT. Established methods won every public-data comparison. [C# study and complete timings](csharp/benchmarks/)

[![Exact Slot Sort versus the fastest independent control on public and constructed inputs in three .NET modes](csharp/benchmarks/comparison.svg)](csharp/benchmarks/results/pairs.csv)

## Source and package usage

The scalar API sorts unsigned 64-bit keys in place and reports the route taken.

[Python](python/README.md) · [Java](java/README.md) · [Rust](rust/README.md) · [Ruby](ruby/README.md) · [C++](cpp/README.md) · [Go](go/README.md) · [C#](csharp/README.md)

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
| C# | [Example](csharp/README.md#source-usage) | [Build and use](csharp/README.md#local-package-usage) | [Pinned installation](csharp/README.md#install-from-github) |

</details>

## Version and installation

All implementations are research-only. Releasing one requires at least 10% less elapsed time against the strongest applicable controls on a relevant public workload, with correct output and independent confirmation.

<details>
<summary>Decision and evidence for each language</summary>

A control-time/candidate-time ratio below 1 favors the control.

| Language | Decision | Public workload evidence |
|---|---|---|
| Python | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.322x. The public benchmark missed the 10% saving. |
| Java | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.137x. The public benchmark missed the 10% saving. |
| Rust | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.492x. The public benchmark missed the 10% saving. |
| Ruby | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.983x. The public benchmark missed the 10% saving. |
| C++ | Research only | On eleven C++ public workload/size combinations, 0 beat the fastest measured external control on median paired time. The strongest PBBS ratio was 0.141x. |
| Go | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.091x. The public benchmark missed the 10% saving. |
| C# | Research only | Exact Slot Sort fell back on both uniform PBBS inputs. The .NET 10 JIT took 10.20 to 14.03 times the fastest independent control in four comparisons. |

[Public benchmark results](../exact-slot-sort/python/benchmarks/public-workloads/) · [Earlier specialized-input results](../exact-slot-sort/python/benchmarks/strengthened-controls/) · [Machine-readable decisions](python/paper/eligibility.json) · [Language coverage](../exact-slot-sort/python/release/language-roster/) · [Python and Ruby runtime modes](../exact-slot-sort/python/benchmarks/runtime-modes/)

</details>

## How it works

Fit one slot per predicted rank. An endpoint outside the fitted range or a repeated slot triggers fallback. Direct placement uses linear time and one key slot per input.

<details>
<summary>Bucket calculation, acceptance guarantee and cost</summary>

For n >= 2 compute R = max - min and s = bit_length(R // n). Define q(x) = (x >> s) - (min >> s). Require q(max) = n - 1. Keep one slot per predicted rank. Any repeated rank rejects the attempt and the original array is sorted with the language fallback.

Successful placement is equivalent to the predicted ranks forming a permutation of 0 through n - 1. A monotone predictor then yields the keys in strictly increasing order. For n >= 4, one key anywhere in each consecutive binary-aligned cell of width 2^s is sufficient to recover s from the extrema. All input permutations qualify.

The eligibility condition is brittle. One repeated address forces a full fallback, and a range test can reject arrays that a more general bucket algorithm would handle. Existing order and a short key domain often favor a library or counting sorter. The successful word-RAM path takes linear time and n key slots plus occupancy. A rejection adds at most linear work to a full fallback. The complete algorithm preserves all multiplicities, including when duplicate keys force fallback.

</details>

## Verification and tests

Run `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true ExactSlotSort.lean` here to check the mathematical model. The ports were tested against independently sorted output. [Lean audit](python/paper/lean-audit.txt) · [Full-output correctness corpus, commands and per-port results](python/benchmarks/correctness-corpus/)

<details>
<summary>Behavior suites and coverage</summary>

[Ruby behavior suite](./ruby/acceptance/) · [Minitest and RSpec coverage](./ruby/test_support/) · [unittest and pytest coverage](./python/benchmarks/python-coverage/) · [Compiled-language coverage](./python/benchmarks/correctness-corpus/compiled-coverage.csv)

</details>

## Benchmarks and reproduction

[Python](../exact-slot-sort/python/benchmarks/README.md) · [Java](../exact-slot-sort/java/benchmarks/README.md) · [Rust](../exact-slot-sort/rust/benchmarks/README.md) · [Ruby](../exact-slot-sort/ruby/benchmarks/README.md) · [C++](../exact-slot-sort/cpp/benchmarks/README.md)

[Generate inputs](../exact-slot-sort/python/benchmarks/fixtures/generate.py) · [Build the paper](../exact-slot-sort/python/paper/build_sort_papers.py) · [Edit the study text](python/paper/study.json)

### Million-key workloads

<details>
<summary>Families, key encodings and measured times</summary>

The [large-input study](python/benchmarks/large-inputs/) covers 1,048,576 keys per input in Python, Java, Rust and Ruby. The seven families include real meter voltages, timestamps with jitter, full-width random words, duplicate-heavy unsigned extremes, and order-preserving encodings of signed integers, finite binary64 values and eight-byte ASCII identifiers. The encoded-key timings exclude encoding and decoding. The study checks the native value order independently. The [comparison table](python/benchmarks/large-inputs/comparison.csv) identifies the fastest measured compatible baseline for every family and language.

</details>

## Related work

This is a deterministic specialization of address-calculation sorting. Isaac and Singleton and the later predicted-position scatter of Kristo et al. establish the broader idea. The new material here is the replication, its per-language costs and the joined formal evidence from the original study. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).
