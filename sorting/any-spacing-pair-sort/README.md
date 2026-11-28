# Any-Spacing Pair Sort

A shift-only scatter guarantee for unknown integer spacing. This is a sorting algorithm for unsigned 64-bit keys in memory. The public functions reorder the caller's sequence and return which route ran.

<!-- readme-comparison:start -->

[![Any-Spacing Pair Sort against the fastest measured baseline for each language and input family](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Each cell names the eligible baseline with the smallest median elapsed time and shows the median of its paired time ratios to Any-Spacing Pair Sort. The candidate was faster in 15 cells, slower in 61. Controls include library sorts, radix and counting methods where measured. NumPy and Numo round trips include conversion to and from the caller’s container. The papers separately report prebuilt typed arrays.

[Chart values](python/paper/readme-comparison.csv) · [Chart source](../exact-slot-sort/python/paper/build_readme_charts.py) · [Python timings](../exact-slot-sort/python/benchmarks/timings.csv) · [Java timings](../exact-slot-sort/java/benchmarks/timings.csv) · [Rust timings](../exact-slot-sort/rust/benchmarks/timings.csv) · [Ruby timings](../exact-slot-sort/ruby/benchmarks/timings.csv)

<!-- readme-comparison:end -->

**Read the [academic paper](Any-Spacing-Pair-Sort.pdf) or inspect the [standalone Lean proof](AnySpacingPairSort.lean).** The paper includes a direct comparison to a related placement rule and a separate chart for each of the five measured languages.

## How it works

Set A = floor((max-min)/n) + 1 and take W to be the largest power of two at most A. Use q(x) = floor(x/W) - floor(min/W), implemented with two shifts. Give each of B = q(max)+1 cells two slots. A third record triggers fallback; otherwise emit singleton keys and sorted pairs.

Assume x_i = b + i D + u_i, with integer D > 0, b >= 0 and 0 <= u_i < D, in any permutation. The span is below nD, so W <= A <= D. For j >= i+2, x_j-x_i >= D+1, too far for one width-W cell. No cell can receive three records. The executable Lean model checks the actual fitted minimum and maximum. For arbitrary inputs B <= 2n+1.

## Where it helps and where it loses

The theorem promises acceptance. Allocating and scanning extra buckets can make this implementation slower than a compact grid or radix sort. Independently sampled keys and multiple records per source interval have no general guarantee. Linear time on the promised family, O(n) auxiliary storage, and at most 2n+1 two-record buckets. Accepted inputs can be much broader than the promise. Rejection adds at most linear work to the fallback. The factor of two concerns available buckets, not whole-program memory.

On the `nondyadic_triple` workload with 65,536 keys, the table compares median nanoseconds per key across five runs on an Apple M1 Pro. “Baseline” means the quickest tested competitor with the same input/output representation in that language. See the paper's language pages and the [full comparison table](python/paper/comparison.csv) for the baseline names, timing ranges and typed-array results.

| Language | This algorithm | Fastest baseline |
| --- | ---: | ---: |
| C++ | 5.77 | 7.06 |
| Java | 6.42 | 7.74 |
| Rust | 6.60 | 5.72 |
| Python | 159.97 | 62.26 |
| Ruby | 272.69 | 106.66 |

## Million-key workloads

The [large-input study](../exact-slot-sort/python/benchmarks/large-inputs/) covers 1,048,576 keys per input in Python, Java, Rust and Ruby. The seven families include real meter voltages, timestamps with jitter, full-width random words, duplicate-heavy unsigned extremes, and order-preserving encodings of signed integers, finite binary64 values and eight-byte ASCII identifiers. The encoded-key timings exclude encoding and decoding. The study checks the native value order independently. The [comparison table](../exact-slot-sort/python/benchmarks/large-inputs/comparison.csv) identifies the fastest measured compatible baseline for every family and language.

## Implementations and tests

- [Python](python/), [Java](java/), [Rust](rust/), [Ruby](ruby/), and [C++](cpp/) contain the implementations and their tests or test entry points.
- Verify the proof from this directory with `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true AnySpacingPairSort.lean`. It imports only the standard library. The [recorded audit](python/paper/lean-audit.txt) identifies the foundational axioms.
- Benchmark and build instructions are available for [Python](../exact-slot-sort/python/benchmarks/README.md), [Java](../exact-slot-sort/java/benchmarks/README.md), [Rust](../exact-slot-sort/rust/benchmarks/README.md), [Ruby](../exact-slot-sort/ruby/benchmarks/README.md), and [C++](../exact-slot-sort/cpp/benchmarks/README.md). Each benchmark directory retains the original per-trial CSV.
- The [shared fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) rebuilds the common inputs. The [paper generator](../exact-slot-sort/python/paper/build_sort_papers.py) uses the recorded trials and the [editable study text](python/paper/study.json).

## Related work

Bucket sorting with a constant load has classical linear work. Here the fitted shift ensures the load bound for an unknown integer spacing and arbitrary phase, with no training or supplied period. We found earlier equal-bucket and interpolation methods; priority for the underlying scheme is unestablished. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).

## Source and local package usage

The links below cover direct source use, package builds from this checkout and consumer examples. The package version is 0.1.0. Registry releases have not been made.

| Language | Use the source | Use a local package |
| --- | --- | --- |
| Python | [Source usage](python/README.md#source-usage) | [Local package usage](python/README.md#local-package-usage) |
| Ruby | [Source usage](ruby/README.md#source-usage) | [Local package usage](ruby/README.md#local-package-usage) |
| Java | [Source usage](java/README.md#source-usage) | [Local package usage](java/README.md#local-package-usage) |
| Rust | [Source usage](rust/README.md#source-usage) | [Local package usage](rust/README.md#local-package-usage) |
