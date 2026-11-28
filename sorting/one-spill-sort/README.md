# One-Spill Sort

[![CC0 1.0 Universal for original work](../exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![Algorithm proofs checked by Lean 4.36.0](../exact-slot-sort/python/paper/badges/lean-4.36.0.svg)](../exact-slot-sort/python/paper/badges/lean-receipt.json) [![Native source tests on six platforms](../exact-slot-sort/python/paper/badges/native-platforms.svg)](../exact-slot-sort/python/release/platforms/matrix.md#one-spill-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only. Established sorts were faster on the public benchmarks.** At CMU PBBS's official small size of 10 million uniform keys, One-Spill Sort in C++ took 638.67 ms. CMU's radix sort took 50.68 ms on the same Apple M1 Pro, using one worker and copying its result back. [CMU radix implementation](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/parallelRadixSort/isort.h) · [Fastest measured alternatives by language](../exact-slot-sort/python/release/alternatives.md#one-spill-sort) · [Paired timings](../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

## What problem does this solve?

A data logger can schedule one capture per fixed-length interval and buffer the resulting timestamps on different workers. Suppose one capture runs late and lands in the following interval. An analyst combining those buffers wants the actual capture times in ascending order, including both times in the crowded interval.

With an 8-tick schedule, `[27, 3, 18, 17]` leaves the interval from 8 through 15 empty and puts 18 and 17 in the interval from 16 through 23. The fitted grid still spans four slots. The sorter keeps the extra key, skips the empty slot, compares the pair, and writes `[3, 17, 18, 27]`. Another crowded interval or a third key in the same interval exhausts the one-spill allowance.

The generated `one_late` and `two_late` fixtures exercise the difference between one repair and fallback. The public PBBS inputs make no promise about the number of collisions. [Fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) · [Public PBBS results](../exact-slot-sort/python/benchmarks/public-workloads/pbbs/)

Every line of our original implementation, proof, and paper is free to copy, change, and redistribute, including commercially and without attribution. [Reuse terms](../../README.md#reuse)

This is a sorting algorithm for unsigned 64-bit keys in memory. The scalar API reorders the caller’s keys in place and reports which route ran.

[Paper](One-Spill-Sort.pdf) · [Lean proof](OneSpillSort.lean) · [Release decisions](#version-and-installation) · [Usage](#source-and-package-usage)

## Performance comparisons

<!-- readme-comparison:start -->

[![One-Spill Sort against the fastest measured baseline for each language and input family](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Each cell names the eligible baseline with the smallest median elapsed time and shows the median of its paired time ratios to One-Spill Sort. The candidate was faster in 11 cells, slower in 65. Controls include library sorts, radix and counting methods where measured. NumPy and Numo round trips include conversion to and from the caller’s container. The papers separately report prebuilt typed arrays.

[Chart values](python/paper/readme-comparison.csv) · [Chart source](../exact-slot-sort/python/paper/build_readme_charts.py) · [Python timings](../exact-slot-sort/python/benchmarks/timings.csv) · [Java timings](../exact-slot-sort/java/benchmarks/timings.csv) · [Rust timings](../exact-slot-sort/rust/benchmarks/timings.csv) · [Ruby timings](../exact-slot-sort/ruby/benchmarks/timings.csv)

<!-- readme-comparison:end -->

A bounded repair is useful for isolated defects. It offers little help when many independently jittered keys cross a fixed grid boundary. For n >= 4 and binary width D >= 2, after half-cell translation with independent uniform within-cell residuals, the exact acceptance probability is (1 + choose(n-1,2)) / 2^(n-1). The success path takes linear time, n primary key slots, occupancy and constant spill storage. The cost is linear plus the chosen fallback on rejection. The theoretical model counts keys; allocator overhead and object representations differ by language.

On the `one_late` workload with 65,536 keys, the table compares median nanoseconds per key across five runs on an Apple M1 Pro. “Baseline” means the quickest tested competitor with the same input/output representation in that language. See the paper's language pages and the [full comparison table](python/paper/comparison.csv) for the baseline names, timing ranges and typed-array results.

| Language | This algorithm | Fastest baseline |
| --- | ---: | ---: |
| Python | 93.44 | 63.42 |
| Java | 1.99 | 4.29 |
| Rust | 1.84 | 3.78 |
| Ruby | 141.62 | 109.77 |
| C++ | 1.62 | 4.01 |

### Go performance

No Go cell passed the paired time and consistency criteria in either the 44-cell initial study or the 18-cell independent panel.

[![Paired timings for the first full Go comparison panel](../exact-slot-sort/go/study/go-sorting-confirmation.png)](../exact-slot-sort/go/study/go-sorting-confirmation.png)

[Study and raw trials](../exact-slot-sort/go/study/)

<!-- public-workloads:start -->

### Published benchmark workloads

[![C++ performance on NASA, PBBS and Sort Benchmark workloads](python/paper/public-workloads.png)](python/paper/public-workloads.png)

Across eleven C++ workload and size combinations, the candidate beat the fastest named external control on median paired time in **0 of 11**. The NASA rows use ten successive official integer-ranking inputs replayed as full sorts in three blocks. PBBS supplies fixed uniform and exponential inputs up to ten million keys. The record rows use three offsets of uniform or skewed 100-byte records and validate every output with upstream valsort. Disk I/O is outside the comparison.

PBBS also tested the same inputs in every language that implements this algorithm, including any available checked native wrappers. Mean-Width additionally has Swift and JavaScript measurements. Across this algorithm’s 14 paired PBBS cases, 0 had a median lead over the fastest external method on each repetition. The five passes at each size reuse the same fixture. The linked data identify the baseline, input representation and runtime.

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
| Go | [Example](go/README.md#source-usage) | [Build and use](go/README.md#local-package-usage) | [Pinned installation](go/README.md#install-from-github) |

## Version and installation

A language release requires a repeatable **10% reduction in elapsed time** against the strongest applicable alternatives on a relevant public workload, with full-output checks and independent confirmation. The tables above retain earlier gains on specialized inputs. A ratio below 1.0x in the decision table favors the control.

| Language | Decision | Public workload evidence |
|---|---|---|
| Python | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.327x. The public benchmark missed the 10% saving. |
| Java | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.138x. The public benchmark missed the 10% saving. |
| Rust | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.485x. The public benchmark missed the 10% saving. |
| Ruby | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.981x. The public benchmark missed the 10% saving. |
| C++ | Research only | On eleven C++ public workload/size combinations, 0 beat the fastest measured external control on median paired time. The strongest PBBS ratio was 0.142x. |
| Go | Research only | Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.092x. The public benchmark missed the 10% saving. |

Use the language guides for direct imports, local package builds and tests. To reproduce a research revision, pin its exact Git commit.

[Public benchmark results](../exact-slot-sort/python/benchmarks/public-workloads/) · [Earlier specialized-input results](../exact-slot-sort/python/benchmarks/strengthened-controls/) · [Machine-readable decisions](python/paper/eligibility.json) · [Language coverage](../exact-slot-sort/python/release/language-roster/) · [Python and Ruby runtime modes](../exact-slot-sort/python/benchmarks/runtime-modes/)

## How it works

For n >= 2, set s = bit_length((max-min) // n) and q(x) = (x >> s) - (min >> s). Require q(max) = n - 1. Record the first key in each slot and one overflow key with its slot. A second overflow triggers fallback on the untouched original. With one overflow, skip the sole empty slot and emit the two keys of the double slot in sorted order.

After the endpoint guard passes, the fast path succeeds exactly when all ranks are in bounds and at least n - 1 different ranks occur. A single doubled bucket can contain equal keys. The Lean reference returns a sorted permutation for arbitrary inputs. Two bulk-copy decompositions in the original native design are equivalent to the cell scan.

## Verification and tests

Verify the proof from this directory with `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true OneSpillSort.lean`. It imports only the standard library. The [recorded audit](python/paper/lean-audit.txt) identifies the foundational axioms. The native ports are tested against independent sorted outputs and checked for consistent fast-path decisions.

[Full-output correctness corpus, commands and per-port results](../exact-slot-sort/python/benchmarks/correctness-corpus/).

[Ruby behavior suite](../exact-slot-sort/ruby/acceptance/) · [Minitest and RSpec coverage](../exact-slot-sort/ruby/test_support/) · [unittest and pytest coverage](../exact-slot-sort/python/benchmarks/python-coverage/) · [Compiled-language coverage](../exact-slot-sort/python/benchmarks/correctness-corpus/compiled-coverage.csv)

## Benchmarks and reproduction

- Benchmark and build instructions are available for [Python](../exact-slot-sort/python/benchmarks/README.md), [Java](../exact-slot-sort/java/benchmarks/README.md), [Rust](../exact-slot-sort/rust/benchmarks/README.md), [Ruby](../exact-slot-sort/ruby/benchmarks/README.md), and [C++](../exact-slot-sort/cpp/benchmarks/README.md). Each benchmark directory retains the original per-trial CSV.
- The [shared fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) rebuilds the common inputs. The [paper generator](../exact-slot-sort/python/paper/build_sort_papers.py) uses the recorded trials and the [editable study text](python/paper/study.json).

### Million-key workloads

The [large-input study](../exact-slot-sort/python/benchmarks/large-inputs/) covers 1,048,576 keys per input in Python, Java, Rust and Ruby. The seven families include real meter voltages, timestamps with jitter, full-width random words, duplicate-heavy unsigned extremes, and order-preserving encodings of signed integers, finite binary64 values and eight-byte ASCII identifiers. The encoded-key timings exclude encoding and decoding. The study checks the native value order independently. The [comparison table](../exact-slot-sort/python/benchmarks/large-inputs/comparison.csv) identifies the fastest measured compatible baseline for every family and language.

## Related work

Predicted positions and collision handlers are established. This experiment isolates a single-spill policy; it measures its benefit against a matched bucket sorter as well as mature library implementations. It also records the cost when the constructed input exceeds the budget by exactly one. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).
