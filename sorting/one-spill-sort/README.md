# One-Spill Sort

A bounded repair for one excess bucket assignment. This is a sorting algorithm for unsigned 64-bit keys in memory. The public functions reorder the caller's sequence and return which route ran.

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

## Source and package usage

Each guide includes a direct-source example, a local package build and runnable tests. All tested implementations retain their source, including those without a release.

| Language | Source | Local package |
|---|---|---|
| Python | [Example](python/README.md#source-usage) | [Build and use](python/README.md#local-package-usage) |
| Java | [Example](java/README.md#source-usage) | [Build and use](java/README.md#local-package-usage) |
| Rust | [Example](rust/README.md#source-usage) | [Build and use](rust/README.md#local-package-usage) |
| Ruby | [Example](ruby/README.md#source-usage) | [Build and use](ruby/README.md#local-package-usage) |
| C++ | [Example](cpp/README.md#source-usage) | [Build and use](cpp/README.md#local-package-usage) |

## Version and installation

For each input, we measure the fraction of time saved against its fastest eligible same-contract competitor. The median must reach **10%** on a named workload, both in the initial study and in independent confirmation. This audit also requires every confirmation pair to favor the candidate in the qualifying operating mode. Each version pin names one implementation.

| Language | Decision | Benchmark finding |
|---|---|---|
| Python | Research only | No matched discovery and confirmation case met the release rule. The initial panel had 44 cells and the fresh panel had 18. |
| Java | [0.1.1](https://github.com/xdlbx/algorithms/releases/tag/one-spill-sort-java-v0.1.1) | 22.2% less median time on one_late (65,536 keys). All nine paired runs beat every eligible control. The fastest by median was dyadic-pair-buckets. |
| Rust | [0.1.1](https://github.com/xdlbx/algorithms/releases/tag/one-spill-sort-rust-v0.1.1) | 48.3% less median time on one_late (4,096 keys). All nine paired runs beat every eligible control. The fastest by median was dyadic-pair-buckets. |
| Ruby | Research only | No matched discovery and confirmation case met the release rule. The initial panel had 44 cells and the fresh panel had 18. |
| C++ | [0.1.1](https://github.com/xdlbx/algorithms/releases/tag/one-spill-sort-cpp-v0.1.1) | 36.2% less median time on one_late (4,096 keys). All nine paired runs beat every eligible control. The fastest by median was dyadic-pair-buckets. |

[Paired timings and decision method](../exact-slot-sort/python/benchmarks/release-qualification/) · [Machine-readable decisions](python/paper/eligibility.json) · [Language coverage](../exact-slot-sort/python/release/language-roster/) · [Python and Ruby execution modes](../exact-slot-sort/python/benchmarks/runtime-modes/)

Each release ZIP contains one language package with its paper, proof, usage instructions and checksums. Select the version in the table to download it. To pin a source checkout, use a language-specific tag.

```sh
git clone --depth 1 --branch one-spill-sort-java-v0.1.1 git@github.com:xdlbx/algorithms.git
cd algorithms/sorting/one-spill-sort/java
```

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
