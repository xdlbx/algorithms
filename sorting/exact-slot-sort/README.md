# Exact Slot Sort

[![CC0 1.0 Universal for original work](python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![Algorithm proofs checked by Lean 4.36.0](python/paper/badges/lean-4.36.0.svg)](python/paper/badges/lean-receipt.json) [![Native source tests on six platforms](python/paper/badges/native-platforms.svg)](python/release/platforms/matrix.md#exact-slot-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only. Established sorts were faster on the public benchmarks.** At CMU PBBS's official small size of 10 million uniform keys, Exact Slot Sort in C++ took 633.64 ms. CMU's radix sort took 50.68 ms on the same Apple M1 Pro, using one worker and copying its result back. [CMU radix implementation](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h) · [Fastest measured alternatives by language](python/release/alternatives.md#exact-slot-sort) · [Paired timings](python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

## What problem does this solve?

A file comparison tool can split two binary files into aligned blocks and report the first differing byte offset in each changed block. Parallel workers can finish out of order. To print those offsets in file order, the favorable batch is a run of consecutive, power-of-two-sized blocks with one offset from every block.

For four 8-byte blocks, suppose the workers return `[27, 3, 17, 12]`. Dividing each offset by 8 and rounding down gives slot numbers `[3, 0, 2, 1]`. Each slot receives one offset, so reading the slots from left to right produces `[3, 12, 17, 27]` with no key comparisons during placement. If some blocks have no differences, the fitted slots can have holes or collisions and the sorter can fall back.

The generated `aligned_jitter` fixture exercises this layout. The independently specified PBBS workloads show how the same code performs on uniform or skewed keys without the one-offset-per-block promise. [Fixture generator](python/benchmarks/fixtures/generate.py) · [Public PBBS results](python/benchmarks/public-workloads/pbbs/)

Every line of our original implementation, proof, and paper is free to copy, change, and redistribute, including commercially and without attribution. [Reuse terms](../../README.md#reuse)

This is a sorting algorithm for unsigned 64-bit keys in memory. The scalar API reorders the caller’s keys in place and reports which route ran.

[Paper](Exact-Slot-Sort.pdf) · [Lean proof](ExactSlotSort.lean) · [Release decisions](#version-and-installation) · [Usage](#source-and-package-usage)

## Performance comparisons

<!-- readme-comparison:start -->

[![Exact Slot Sort against the fastest measured baseline for each language and input family](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Each cell names the eligible baseline with the smallest median elapsed time and shows the median of its paired time ratios to Exact Slot Sort. The candidate was faster in 9 cells, slower in 67. Controls include library sorts, radix and counting methods where measured. NumPy and Numo round trips include conversion to and from the caller’s container. The papers separately report prebuilt typed arrays.

[Chart values](python/paper/readme-comparison.csv) · [Chart source](python/paper/build_readme_charts.py) · [Python timings](python/benchmarks/timings.csv) · [Java timings](java/benchmarks/timings.csv) · [Rust timings](rust/benchmarks/timings.csv) · [Ruby timings](ruby/benchmarks/timings.csv)

<!-- readme-comparison:end -->

The eligibility condition is brittle. One repeated address forces a full fallback, and a range test can reject arrays that a more general bucket algorithm would handle. Existing order and a short key domain often favor a library or counting sorter. The successful word-RAM path takes linear time and n key slots plus occupancy. A rejection adds at most linear work to a full fallback. The complete algorithm preserves all multiplicities, including when duplicate keys force fallback.

On the `aligned_jitter` workload with 65,536 keys, the table compares median nanoseconds per key across five runs on an Apple M1 Pro. “Baseline” means the quickest tested competitor with the same input/output representation in that language. See the paper's language pages and the [full comparison table](python/paper/comparison.csv) for the baseline names, timing ranges and typed-array results.

| Language | This algorithm | Fastest baseline |
| --- | ---: | ---: |
| Python | 94.25 | 62.70 |
| Java | 1.97 | 4.30 |
| Rust | 1.97 | 3.89 |
| Ruby | 144.32 | 110.02 |
| C++ | 1.86 | 4.16 |

### Go performance

No Go cell passed the paired time and consistency criteria in either the 44-cell initial study or the 18-cell independent panel.

[![Paired timings for the first full Go comparison panel](go/study/go-sorting-confirmation.png)](go/study/go-sorting-confirmation.png)

[Study and raw trials](go/study/)

<!-- public-workloads:start -->

### Published benchmark workloads

[![C++ performance on NASA, PBBS and Sort Benchmark workloads](python/paper/public-workloads.png)](python/paper/public-workloads.png)

Across eleven C++ workload and size combinations, the candidate beat the fastest named external control on median paired time in **0 of 11**. The NASA rows use ten successive official integer-ranking inputs replayed as full sorts in three blocks. PBBS supplies fixed uniform and exponential inputs up to ten million keys. The record rows use three offsets of uniform or skewed 100-byte records and validate every output with upstream valsort. Disk I/O is outside the comparison.

The first PBBS study tested the same inputs across the six languages available at the time, including the checked native wrappers. Mean-Width additionally has Swift and JavaScript measurements. Across this algorithm’s 14 paired PBBS cases, 0 had a median lead over the fastest external method on each repetition. The five passes at each size reuse the same fixture. The linked data identify the baseline, input representation and runtime.

[Source, protocol and three reproductions](../exact-slot-sort/python/benchmarks/public-workloads/) · [C++ chart values](../exact-slot-sort/python/benchmarks/public-workloads/cpp-summary.csv) · [PBBS comparisons by language](../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv) · [Specialized release workloads](../exact-slot-sort/python/benchmarks/strengthened-controls/)

<!-- public-workloads:end -->

### C# performance

The .NET 10 JIT took **10.20–14.03 times** the fastest independent sort on the two uniform million-key PBBS inputs. The fit found a collision on the scaled input and rejected the range on the held-out window. On constructed inputs with exactly one key per dyadic slot and jitter inside each slot, Exact Slot Sort won 11 of 12 worker comparisons across .NET 10 JIT, .NET 11 JIT and .NET 10 Native AOT. Established methods won every public-data comparison. [C# study and complete timings](csharp/benchmarks/)

[![Exact Slot Sort versus the fastest independent control on public and constructed inputs in three .NET modes](csharp/benchmarks/comparison.svg)](csharp/benchmarks/results/pairs.csv)

## Source and package usage

Each guide includes a direct-source example, a local package build and runnable tests. All tested implementations retain their source, including those without a release.

| Language | Source | Local package | GitHub dependency |
|---|---|---|---|
| Python | [Example](python/README.md#source-usage) | [Build and use](python/README.md#local-package-usage) | [Pinned installation](python/README.md#install-from-github) |
| Java | [Example](java/README.md#source-usage) | [Build and use](java/README.md#local-package-usage) | [Pinned installation](java/README.md#install-from-github) |
| Rust | [Example](rust/README.md#source-usage) | [Build and use](rust/README.md#local-package-usage) | [Pinned installation](rust/README.md#install-from-github) |
| Ruby | [Example](ruby/README.md#source-usage) | [Build and use](ruby/README.md#local-package-usage) | [Pinned installation](ruby/README.md#install-from-github) |
| C++ | [Example](cpp/README.md#source-usage) | [Build and use](cpp/README.md#local-package-usage) | [Pinned installation](cpp/README.md#install-from-github) |
| Go | [Example](go/README.md#source-usage) | [Build and use](go/README.md#local-package-usage) | [Pinned installation](go/README.md#install-from-github) |
| C# | [Example](csharp/README.md#source-usage) | [Build and use](csharp/README.md#local-package-usage) | [Pinned installation](csharp/README.md#install-from-github) |

## Version and installation

A language release requires a repeatable **10% reduction in elapsed time** against the strongest applicable alternatives on a relevant public workload, with full-output checks and independent confirmation. The tables above retain earlier gains on specialized inputs. A ratio below 1.0x in the decision table favors the control.

| Language | Decision | Public workload evidence |
|---|---|---|
| Python | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.322x. The public benchmark missed the 10% saving. |
| Java | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.137x. The public benchmark missed the 10% saving. |
| Rust | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.492x. The public benchmark missed the 10% saving. |
| Ruby | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.983x. The public benchmark missed the 10% saving. |
| C++ | Research only | On eleven C++ public workload/size combinations, 0 beat the fastest measured external control on median paired time. The strongest PBBS ratio was 0.141x. |
| Go | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.091x. The public benchmark missed the 10% saving. |
| C# | Research only | Exact Slot Sort fell back on both uniform PBBS inputs. The .NET 10 JIT took 10.20 to 14.03 times the fastest independent control in four comparisons. |

Use the language guides for direct imports, local package builds and tests. To reproduce a research revision, pin its exact Git commit.

[Public benchmark results](../exact-slot-sort/python/benchmarks/public-workloads/) · [Earlier specialized-input results](../exact-slot-sort/python/benchmarks/strengthened-controls/) · [Machine-readable decisions](python/paper/eligibility.json) · [Language coverage](../exact-slot-sort/python/release/language-roster/) · [Python and Ruby runtime modes](../exact-slot-sort/python/benchmarks/runtime-modes/)

## How it works

For n >= 2 compute R = max - min and s = bit_length(R // n). Define q(x) = (x >> s) - (min >> s). Require q(max) = n - 1. Keep one slot per predicted rank. Any repeated rank rejects the attempt and the original array is sorted with the language fallback.

Successful placement is equivalent to the predicted ranks forming a permutation of 0 through n - 1. A monotone predictor then yields the keys in strictly increasing order. For n >= 4, one key anywhere in each consecutive binary-aligned cell of width 2^s is sufficient to recover s from the extrema. All input permutations qualify.

## Verification and tests

Verify the proof from this directory with `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true ExactSlotSort.lean`. It imports only the standard library. The [recorded audit](python/paper/lean-audit.txt) identifies the foundational axioms. The native ports are tested against independent sorted outputs and checked for consistent fast-path decisions.

[Full-output correctness corpus, commands and per-port results](python/benchmarks/correctness-corpus/).

[Ruby behavior suite](./ruby/acceptance/) · [Minitest and RSpec coverage](./ruby/test_support/) · [unittest and pytest coverage](./python/benchmarks/python-coverage/) · [Compiled-language coverage](./python/benchmarks/correctness-corpus/compiled-coverage.csv)

## Benchmarks and reproduction

- Benchmark and build instructions are available for [Python](../exact-slot-sort/python/benchmarks/README.md), [Java](../exact-slot-sort/java/benchmarks/README.md), [Rust](../exact-slot-sort/rust/benchmarks/README.md), [Ruby](../exact-slot-sort/ruby/benchmarks/README.md), and [C++](../exact-slot-sort/cpp/benchmarks/README.md). Each benchmark directory retains the original per-trial CSV.
- The [shared fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) rebuilds the common inputs. The [paper generator](../exact-slot-sort/python/paper/build_sort_papers.py) uses the recorded trials and the [editable study text](python/paper/study.json).

### Million-key workloads

The [large-input study](python/benchmarks/large-inputs/) covers 1,048,576 keys per input in Python, Java, Rust and Ruby. The seven families include real meter voltages, timestamps with jitter, full-width random words, duplicate-heavy unsigned extremes, and order-preserving encodings of signed integers, finite binary64 values and eight-byte ASCII identifiers. The encoded-key timings exclude encoding and decoding. The study checks the native value order independently. The [comparison table](python/benchmarks/large-inputs/comparison.csv) identifies the fastest measured compatible baseline for every family and language.

## Related work

This is a deterministic specialization of address-calculation sorting. Isaac and Singleton and the later predicted-position scatter of Kristo et al. establish the broader idea. The new material here is the replication, its per-language costs and the joined formal evidence from the original study. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).
