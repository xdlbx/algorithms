# Twin-Bucket Sort

Removing the global collision budget on a compact binary grid. This is a sorting algorithm for unsigned 64-bit keys in memory. The public functions reorder the caller's sequence and return which route ran.

[Paper](Twin-Bucket-Sort.pdf) · [Lean proof](TwinBucketSort.lean) · [Release decisions](#version-and-installation) · [Usage](#source-and-package-usage)

## Performance comparisons

<!-- readme-comparison:start -->

[![Twin-Bucket Sort against the fastest measured baseline for each language and input family](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Each cell names the eligible baseline with the smallest median elapsed time and shows the median of its paired time ratios to Twin-Bucket Sort. The candidate was faster in 14 cells, slower in 62. Controls include library sorts, radix and counting methods where measured. NumPy and Numo round trips include conversion to and from the caller’s container. The papers separately report prebuilt typed arrays.

[Chart values](python/paper/readme-comparison.csv) · [Chart source](../exact-slot-sort/python/paper/build_readme_charts.py) · [Python timings](../exact-slot-sort/python/benchmarks/timings.csv) · [Java timings](../exact-slot-sort/java/benchmarks/timings.csv) · [Rust timings](../exact-slot-sort/rust/benchmarks/timings.csv) · [Ruby timings](../exact-slot-sort/ruby/benchmarks/timings.csv)

<!-- readme-comparison:end -->

Upper rounding can make a fitted bucket wider than a nonbinary source interval. A triple can then force fallback. Deciding when the additional scan and larger two-record table pay off is a hardware and runtime question. With constant capacity, a successful attempt has O(n+B) time and O(B) auxiliary memory. B <= n+1. A failed attempt adds O(n) work to fallback. The C++ structure uses two words and an occupancy byte per physical bucket, excluding overhead.

On the `half_shift` workload with 65,536 keys, the table compares median nanoseconds per key across five runs on an Apple M1 Pro. “Baseline” means the quickest tested competitor with the same input/output representation in that language. See the paper's language pages and the [full comparison table](python/paper/comparison.csv) for the baseline names, timing ranges and typed-array results.

| Language | This algorithm | Fastest baseline |
| --- | ---: | ---: |
| Python | 166.56 | 66.29 |
| Java | 9.29 | 8.03 |
| Rust | 7.46 | 6.47 |
| Ruby | 296.45 | 107.04 |
| C++ | 6.88 | 7.20 |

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
| Java | Research only | An initial lead did not meet the release rule on the matched confirmation family and size. Independent panel tested 18 cells. |
| Rust | Research only | An initial lead did not meet the release rule on the matched confirmation family and size. Independent panel tested 18 cells. |
| Ruby | Research only | No matched discovery and confirmation case met the release rule. The initial panel had 44 cells and the fresh panel had 18. |
| C++ | [0.1.1](https://github.com/xdlbx/algorithms/releases/tag/twin-bucket-sort-cpp-v0.1.1) | 30.9% less median time on two_late (4,096 keys). All nine paired runs beat every eligible control. The fastest by median was matched-bucket. |

[Paired timings and decision method](../exact-slot-sort/python/benchmarks/release-qualification/) · [Machine-readable decisions](python/paper/eligibility.json) · [Language coverage](../exact-slot-sort/python/release/language-roster/) · [Python and Ruby execution modes](../exact-slot-sort/python/benchmarks/runtime-modes/)

Each release ZIP contains one language package with its paper, proof, usage instructions and checksums. Select the version in the table to download it. To pin a source checkout, use a language-specific tag.

```sh
git clone --depth 1 --branch twin-bucket-sort-cpp-v0.1.1 git@github.com:xdlbx/algorithms.git
cd algorithms/sorting/twin-bucket-sort/cpp
```

## How it works

For n >= 2 use s = bit_length((max-min) // n). Address q(x) = (x >> s) - (min >> s). Allocate B = q(max) + 1 buckets. Each bucket can hold two keys. A third insertion into the same bucket triggers native sorting of the original; otherwise scan the buckets and order each pair.

Every permutation of one jittered key per consecutive cell of power-of-two width D is accepted for n >= 4, with any common translation that keeps keys in range. The span recovers D. Two keys whose source indices differ by at least two are more than D units apart, so they cannot collide in the same width-D cell. At most n + 1 physical buckets are required.

## Verification and tests

Verify the proof from this directory with `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true TwinBucketSort.lean`. It imports only the standard library. The [recorded audit](python/paper/lean-audit.txt) identifies the foundational axioms. The native ports are tested against independent sorted outputs and checked for consistent fast-path decisions.

[Full-output correctness corpus, commands and per-port results](../exact-slot-sort/python/benchmarks/correctness-corpus/).

[Ruby behavior suite](../exact-slot-sort/ruby/acceptance/) · [Minitest and RSpec coverage](../exact-slot-sort/ruby/test_support/) · [unittest and pytest coverage](../exact-slot-sort/python/benchmarks/python-coverage/) · [Compiled-language coverage](../exact-slot-sort/python/benchmarks/correctness-corpus/compiled-coverage.csv)

## Benchmarks and reproduction

- Benchmark and build instructions are available for [Python](../exact-slot-sort/python/benchmarks/README.md), [Java](../exact-slot-sort/java/benchmarks/README.md), [Rust](../exact-slot-sort/rust/benchmarks/README.md), [Ruby](../exact-slot-sort/ruby/benchmarks/README.md), and [C++](../exact-slot-sort/cpp/benchmarks/README.md). Each benchmark directory retains the original per-trial CSV.
- The [shared fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) rebuilds the common inputs. The [paper generator](../exact-slot-sort/python/paper/build_sort_papers.py) uses the recorded trials and the [editable study text](python/paper/study.json).

### Million-key workloads

The [large-input study](../exact-slot-sort/python/benchmarks/large-inputs/) covers 1,048,576 keys per input in Python, Java, Rust and Ruby. The seven families include real meter voltages, timestamps with jitter, full-width random words, duplicate-heavy unsigned extremes, and order-preserving encodings of signed integers, finite binary64 values and eight-byte ASCII identifiers. The encoded-key timings exclude encoding and decoding. The study checks the native value order independently. The [comparison table](../exact-slot-sort/python/benchmarks/large-inputs/comparison.csv) identifies the fastest measured compatible baseline for every family and language.

## Related work

This is fixed-capacity distribution sorting. Previous interpolation and learned sorters already distribute numerical keys to ordered buckets. The contribution is an explicit phase-robust input family, a verified finite-space bound, and a five-language cost comparison. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).
