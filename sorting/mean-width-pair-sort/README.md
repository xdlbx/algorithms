# Mean-Width Pair Sort

A one-pass scatter certificate with at most n buckets. This is a sorting algorithm for unsigned 64-bit keys in memory. The public functions reorder the caller's sequence and return which route ran.

<!-- readme-comparison:start -->

[![Mean-Width Pair Sort against the fastest measured baseline for each language and input family](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Each cell names the eligible baseline with the smallest median elapsed time and shows the median of its paired time ratios to Mean-Width Pair Sort. The candidate was faster in 7 cells, slower in 69. Controls include library sorts, radix and counting methods where measured. NumPy and Numo round trips include conversion to and from the caller’s container. The papers separately report prebuilt typed arrays.

[Chart values](python/paper/readme-comparison.csv) · [Chart source](../exact-slot-sort/python/paper/build_readme_charts.py) · [Python timings](../exact-slot-sort/python/benchmarks/timings.csv) · [Java timings](../exact-slot-sort/java/benchmarks/timings.csv) · [Rust timings](../exact-slot-sort/rust/benchmarks/timings.csv) · [Ruby timings](../exact-slot-sort/ruby/benchmarks/timings.csv)

<!-- readme-comparison:end -->

**Read the [academic paper](Mean-Width-Pair-Sort.pdf) or inspect the [standalone Lean proof](MeanWidthPairSort.lean).** The paper includes a direct comparison to a related placement rule and a separate chart for each of the five measured languages.

## How it works

For n >= 2 let W = floor((max-min)/n) + 1. Compute q(x) = floor((x-min)/W) with unsigned integer arithmetic. Allocate B = q(max)+1 two-record buckets. Emit occupied buckets in order unless a third item hits the same bucket, in which case sort the original by the language fallback.

By construction max-min < nW, so B <= n. When x_i = b+iD+u_i with 0 <= u_i < D and D an unknown positive integer, the span is less than nD and W <= D. Two source indices separated by at least two have keys more than D apart. Thus every permutation succeeds under all offsets, and the complete model sorts arbitrary inputs correctly.

## Where it helps and where it loses

Uniform independent values can create a triple very early. A successful scatter also need not improve latency: object allocation, interpreter loops, specialized radix kernels and existing order can dominate. Real measurements in seconds and centivolts show sharply different rankings. Linear successful time and at most n two-record buckets. This trades per-key division for tighter storage. Exact uint64 arithmetic avoids floating-point loss on large-magnitude keys. Native fallback bounds govern off-promise worst-case time.

On the `trace_seconds` workload with 65,536 keys, the table compares median nanoseconds per key across five runs on an Apple M1 Pro. “Baseline” means the quickest tested competitor with the same input/output representation in that language. See the paper's language pages and the [full comparison table](python/paper/comparison.csv) for the baseline names, timing ranges and typed-array results.

| Language | This algorithm | Fastest baseline |
| --- | ---: | ---: |
| C++ | 2.13 | 4.27 |
| Java | 2.59 | 4.44 |
| Rust | 3.06 | 4.41 |
| Python | 126.94 | 55.67 |
| Ruby | 180.80 | 90.62 |

## Missing observations

If **n** observations occupy distinct cells among **n + g** consecutive source cells of width **D**, then **gD ≤ n** guarantees that every permutation takes the fast path. The fitted width can rise to **D + 1**. A triple still cannot fit. The guarantee is sharp across the full family. For every n ≥ 4, take D = 1 and the keys 0, 1, …, n − 2, 2n. One unit over budget, the fitted width is three and the first three keys collide. Both statements are machine checked in the [Lean proof](MeanWidthPairSort.lean).

Exactly at the bound, a shuffled series of 60,000 real meter timestamps with 1,000 observations omitted ran 1.47× as fast as the fastest tested matching baseline in C++ and 1.40× in Rust. Java was within one percent. Python and Ruby lost. Synthetic jitter inputs with the same guarantee completed the fast path and lost in every language. The [five-language companion panel](python/benchmarks/missing-cells/) includes all 900 additional timings and the scalar geometry checks.

## Million-key workloads

The [large-input study](../exact-slot-sort/python/benchmarks/large-inputs/) covers 1,048,576 keys per input in Python, Java, Rust and Ruby. The seven families include real meter voltages, timestamps with jitter, full-width random words, duplicate-heavy unsigned extremes, and order-preserving encodings of signed integers, finite binary64 values and eight-byte ASCII identifiers. The encoded-key timings exclude encoding and decoding. The study checks the native value order independently. The [comparison table](../exact-slot-sort/python/benchmarks/large-inputs/comparison.csv) identifies the fastest measured compatible baseline for every family and language.

## Implementations and tests

- [Python](python/), [Java](java/), [Rust](rust/), [Ruby](ruby/), and [C++](cpp/) contain the implementations and their tests or test entry points.
- Verify the proof from this directory with `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true MeanWidthPairSort.lean`. It imports only the standard library. The [recorded audit](python/paper/lean-audit.txt) identifies the foundational axioms.
- Benchmark and build instructions are available for [Python](../exact-slot-sort/python/benchmarks/README.md), [Java](../exact-slot-sort/java/benchmarks/README.md), [Rust](../exact-slot-sort/rust/benchmarks/README.md), [Ruby](../exact-slot-sort/ruby/benchmarks/README.md), and [C++](../exact-slot-sort/cpp/benchmarks/README.md). Each benchmark directory retains the original per-trial CSV.
- The [shared fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) rebuilds the common inputs. The [paper generator](../exact-slot-sort/python/paper/build_sort_papers.py) uses the recorded trials and the [editable study text](python/paper/study.json).

## Related work

Toussaint already studied extrema-derived equal-width bucket sorting. We treat this as a verified deterministic two-record specialization and a comparison of integer and dyadic fits. No universal speed or priority claim follows from the benchmark. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).

## Source and local package usage

The links below cover direct source use, package builds from this checkout and consumer examples. The package version is 0.1.0. Registry releases have not been made.

| Language | Use the source | Use a local package |
| --- | --- | --- |
| Python | [Source usage](python/README.md#source-usage) | [Local package usage](python/README.md#local-package-usage) |
| Ruby | [Source usage](ruby/README.md#source-usage) | [Local package usage](ruby/README.md#local-package-usage) |
| Java | [Source usage](java/README.md#source-usage) | [Local package usage](java/README.md#local-package-usage) |
| Rust | [Source usage](rust/README.md#source-usage) | [Local package usage](rust/README.md#local-package-usage) |
