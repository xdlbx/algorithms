# Any-Spacing Pair Sort

A shift-only scatter guarantee for unknown integer spacing. This is a sorting algorithm for unsigned 64-bit keys in memory. The public functions reorder the caller's sequence and return which route ran.

[Paper](Any-Spacing-Pair-Sort.pdf) · [Lean proof](AnySpacingPairSort.lean) · [Release decisions](#version-and-installation) · [Usage](#source-and-package-usage)

## Performance comparisons

<!-- readme-comparison:start -->

[![Any-Spacing Pair Sort against the fastest measured baseline for each language and input family](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Each cell names the eligible baseline with the smallest median elapsed time and shows the median of its paired time ratios to Any-Spacing Pair Sort. The candidate was faster in 15 cells, slower in 61. Controls include library sorts, radix and counting methods where measured. NumPy and Numo round trips include conversion to and from the caller’s container. The papers separately report prebuilt typed arrays.

[Chart values](python/paper/readme-comparison.csv) · [Chart source](../exact-slot-sort/python/paper/build_readme_charts.py) · [Python timings](../exact-slot-sort/python/benchmarks/timings.csv) · [Java timings](../exact-slot-sort/java/benchmarks/timings.csv) · [Rust timings](../exact-slot-sort/rust/benchmarks/timings.csv) · [Ruby timings](../exact-slot-sort/ruby/benchmarks/timings.csv)

<!-- readme-comparison:end -->

The theorem promises acceptance. Allocating and scanning extra buckets can make this implementation slower than a compact grid or radix sort. Independently sampled keys and multiple records per source interval have no general guarantee. Linear time on the promised family, O(n) auxiliary storage, and at most 2n+1 two-record buckets. Accepted inputs can be much broader than the promise. Rejection adds at most linear work to the fallback. The factor of two concerns available buckets, not whole-program memory.

On the `nondyadic_triple` workload with 65,536 keys, the table compares median nanoseconds per key across five runs on an Apple M1 Pro. “Baseline” means the quickest tested competitor with the same input/output representation in that language. See the paper's language pages and the [full comparison table](python/paper/comparison.csv) for the baseline names, timing ranges and typed-array results.

| Language | This algorithm | Fastest baseline |
| --- | ---: | ---: |
| Python | 159.97 | 62.26 |
| Java | 6.42 | 7.74 |
| Rust | 6.60 | 5.72 |
| Ruby | 272.69 | 106.66 |
| C++ | 5.77 | 7.06 |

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
| Java | [0.1.1](https://github.com/xdlbx/algorithms/releases/tag/any-spacing-pair-sort-java-v0.1.1) | 13.8% less median time on nondyadic_triple (65,536 keys). All nine paired runs beat every eligible control. The fastest by median was matched-bucket. |
| Rust | Research only | No matched discovery and confirmation case met the release rule. The initial panel had 44 cells and the fresh panel had 18. |
| Ruby | Research only | No matched discovery and confirmation case met the release rule. The initial panel had 44 cells and the fresh panel had 18. |
| C++ | Research only | An initial lead did not meet the release rule on the matched confirmation family and size. Independent panel tested 18 cells. |

[Paired timings and decision method](../exact-slot-sort/python/benchmarks/release-qualification/) · [Machine-readable decisions](python/paper/eligibility.json) · [Language coverage](../exact-slot-sort/python/release/language-roster/) · [Python and Ruby execution modes](../exact-slot-sort/python/benchmarks/runtime-modes/)

Each release ZIP contains one language package with its paper, proof, usage instructions and checksums. Select the version in the table to download it. To pin a source checkout, use a language-specific tag.

```sh
git clone --depth 1 --branch any-spacing-pair-sort-java-v0.1.1 git@github.com:xdlbx/algorithms.git
cd algorithms/sorting/any-spacing-pair-sort/java
```

## How it works

Set A = floor((max-min)/n) + 1 and take W to be the largest power of two at most A. Use q(x) = floor(x/W) - floor(min/W), implemented with two shifts. Give each of B = q(max)+1 cells two slots. A third record triggers fallback; otherwise emit singleton keys and sorted pairs.

Assume x_i = b + i D + u_i, with integer D > 0, b >= 0 and 0 <= u_i < D, in any permutation. The span is below nD, so W <= A <= D. For j >= i+2, x_j-x_i >= D+1, too far for one width-W cell. No cell can receive three records. The executable Lean model checks the actual fitted minimum and maximum. For arbitrary inputs B <= 2n+1.

## Verification and tests

Verify the proof from this directory with `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true AnySpacingPairSort.lean`. It imports only the standard library. The [recorded audit](python/paper/lean-audit.txt) identifies the foundational axioms. The native ports are tested against independent sorted outputs and checked for consistent fast-path decisions.

[Full-output correctness corpus, commands and per-port results](../exact-slot-sort/python/benchmarks/correctness-corpus/).

[Ruby behavior suite](../exact-slot-sort/ruby/acceptance/) · [Minitest and RSpec coverage](../exact-slot-sort/ruby/test_support/) · [unittest and pytest coverage](../exact-slot-sort/python/benchmarks/python-coverage/) · [Compiled-language coverage](../exact-slot-sort/python/benchmarks/correctness-corpus/compiled-coverage.csv)

## Benchmarks and reproduction

- Benchmark and build instructions are available for [Python](../exact-slot-sort/python/benchmarks/README.md), [Java](../exact-slot-sort/java/benchmarks/README.md), [Rust](../exact-slot-sort/rust/benchmarks/README.md), [Ruby](../exact-slot-sort/ruby/benchmarks/README.md), and [C++](../exact-slot-sort/cpp/benchmarks/README.md). Each benchmark directory retains the original per-trial CSV.
- The [shared fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) rebuilds the common inputs. The [paper generator](../exact-slot-sort/python/paper/build_sort_papers.py) uses the recorded trials and the [editable study text](python/paper/study.json).

### Million-key workloads

The [large-input study](../exact-slot-sort/python/benchmarks/large-inputs/) covers 1,048,576 keys per input in Python, Java, Rust and Ruby. The seven families include real meter voltages, timestamps with jitter, full-width random words, duplicate-heavy unsigned extremes, and order-preserving encodings of signed integers, finite binary64 values and eight-byte ASCII identifiers. The encoded-key timings exclude encoding and decoding. The study checks the native value order independently. The [comparison table](../exact-slot-sort/python/benchmarks/large-inputs/comparison.csv) identifies the fastest measured compatible baseline for every family and language.

## Related work

Bucket sorting with a constant load has classical linear work. Here the fitted shift ensures the load bound for an unknown integer spacing and arbitrary phase, with no training or supplied period. We found earlier equal-bucket and interpolation methods; priority for the underlying scheme is unestablished. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).
