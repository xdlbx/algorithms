# Mean-Width Pair Sort

A one-pass scatter certificate with at most n buckets. This is a sorting algorithm for unsigned 64-bit keys in memory. The public functions reorder the caller's sequence and return which route ran.

[Paper](Mean-Width-Pair-Sort.pdf) · [Lean proof](MeanWidthPairSort.lean) · [Release 0.1.0](https://github.com/xdlbx/algorithms/releases/tag/mean-width-pair-sort-v0.1.0) · [Usage](#source-and-package-usage)

## Performance comparisons

<!-- readme-comparison:start -->

[![Mean-Width Pair Sort against the fastest measured baseline for each language and input family](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Each cell names the eligible baseline with the smallest median elapsed time and shows the median of its paired time ratios to Mean-Width Pair Sort. The candidate was faster in 7 cells, slower in 69. Controls include library sorts, radix and counting methods where measured. NumPy and Numo round trips include conversion to and from the caller’s container. The papers separately report prebuilt typed arrays.

[Chart values](python/paper/readme-comparison.csv) · [Chart source](../exact-slot-sort/python/paper/build_readme_charts.py) · [Python timings](../exact-slot-sort/python/benchmarks/timings.csv) · [Java timings](../exact-slot-sort/java/benchmarks/timings.csv) · [Rust timings](../exact-slot-sort/rust/benchmarks/timings.csv) · [Ruby timings](../exact-slot-sort/ruby/benchmarks/timings.csv)

<!-- readme-comparison:end -->

Uniform independent values can create a triple very early. A successful scatter also need not improve latency: object allocation, interpreter loops, specialized radix kernels and existing order can dominate. Real measurements in seconds and centivolts show sharply different rankings. Linear successful time and at most n two-record buckets. This trades per-key division for tighter storage. Exact uint64 arithmetic avoids floating-point loss on large-magnitude keys. Native fallback bounds govern off-promise worst-case time.

On the `trace_seconds` workload with 65,536 keys, the table compares median nanoseconds per key across five runs on an Apple M1 Pro. “Baseline” means the quickest tested competitor with the same input/output representation in that language. See the paper's language pages and the [full comparison table](python/paper/comparison.csv) for the baseline names, timing ranges and typed-array results.

| Language | This algorithm | Fastest baseline |
| --- | ---: | ---: |
| Python | 126.94 | 55.67 |
| Java | 2.59 | 4.44 |
| Rust | 3.06 | 4.41 |
| Ruby | 180.80 | 90.62 |
| C++ | 2.13 | 4.27 |

### Compiler and language bindings

The optional native **0.1.0 package API** sorted 262,144 shuffled meter timestamps in 28.94 ns/key from a Python list and 63.83 ns/key from a Ruby Array, including validation, conversion, and writeback. That was **2.10×** the speed of the fastest measured Python library control and **1.63×** in Ruby. On duplicate-rich meter voltage, the same ratios fell to **0.74×** and **0.26×**. See the [public package timings](python/benchmarks/native-binding/package-results.md) and the separately measured [native bridge and prepacked inputs](python/benchmarks/native-binding/). The [Python](python/README.md) and [Ruby](ruby/README.md) guides show how to opt in. The default is the pure implementation.

A Lean-verified, range-checked reciprocal can reduce the inner bucket calculation to one multiply-high instruction on ARM64. On this CPU it helped some nonbinary strata and lost to the original division on the smaller real clock input. See the [compiler study](cpp/compiler-study/) for the disassembly, all four compilation profiles and an independent libdivide comparison.

## Source and package usage

The language guides include a runnable source example, instructions for building and consuming a local package, and its tests. The distributed package version is **0.1.0**.

| Language | Use the source | Use the package |
| --- | --- | --- |
| Python | [Source example](python/README.md#source-usage) | [Local package](python/README.md#local-package-usage) |
| Java | [Source example](java/README.md#source-usage) | [Local package](java/README.md#local-package-usage) |
| Rust | [Source example](rust/README.md#source-usage) | [Local package](rust/README.md#local-package-usage) |
| Ruby | [Source example](ruby/README.md#source-usage) | [Local package](ruby/README.md#local-package-usage) |
| C++ | [Source example](cpp/README.md#source-usage) | [Local package](cpp/README.md#local-package-usage) |

## Version and installation

Version **0.1.0** uses the scoped tag `mean-width-pair-sort-v0.1.0`. With access to this private repository, the [versioned release](https://github.com/xdlbx/algorithms/releases/tag/mean-width-pair-sort-v0.1.0) supplies an offline ZIP with the wheel, gem, JAR, crate, paper, proof and checksums.

To check out exactly this version and install the Java artifact into your local Maven repository:

```sh
git clone --depth 1 --branch mean-width-pair-sort-v0.1.0 git@github.com:xdlbx/algorithms.git algorithms-mean-width-pair-sort-v0.1.0
git -C algorithms-mean-width-pair-sort-v0.1.0 checkout --detach mean-width-pair-sort-v0.1.0
git -C algorithms-mean-width-pair-sort-v0.1.0 rev-parse HEAD
mvn -f algorithms-mean-width-pair-sort-v0.1.0/sorting/mean-width-pair-sort/java/pom.xml install
```

Install the Python package directly from its tagged monorepo subdirectory:

```sh
python -m pip install 'mean-width-pair-sort @ git+ssh://git@github.com/xdlbx/algorithms.git@mean-width-pair-sort-v0.1.0#subdirectory=sorting/mean-width-pair-sort/python'
```

For a Rust consumer, add the tagged Git dependency under `[dependencies]` in Cargo.toml:

```toml
mean-width-pair-sort = { git = "ssh://git@github.com/xdlbx/algorithms.git", tag = "mean-width-pair-sort-v0.1.0", version = "=0.1.0" }
```

If Git can access the private repository over SSH and Cargo reports an SSH-agent authentication error, run `CARGO_NET_GIT_FETCH_WITH_CLI=true cargo build` in the consumer project. Cargo then uses the same Git executable and SSH configuration as the successful clone.

For a Ruby consumer, add the following to its Gemfile, then run `bundle install`:

```ruby
gem 'mean-width-pair-sort', '= 0.1.0', git: 'ssh://git@github.com/xdlbx/algorithms.git',
    tag: 'mean-width-pair-sort-v0.1.0', glob: 'sorting/mean-width-pair-sort/ruby/*.gemspec'
```

See the [Python](python/README.md), [Java](java/README.md), [Ruby](ruby/README.md) and [Rust](rust/README.md) guides for public APIs, local builds and usage examples.

## How it works

For n >= 2 let W = floor((max-min)/n) + 1. Compute q(x) = floor((x-min)/W) with unsigned integer arithmetic. Allocate B = q(max)+1 two-record buckets. Emit occupied buckets in order unless a third item hits the same bucket, in which case sort the original by the language fallback.

By construction max-min < nW, so B <= n. When x_i = b+iD+u_i with 0 <= u_i < D and D an unknown positive integer, the span is less than nD and W <= D. Two source indices separated by at least two have keys more than D apart. Thus every permutation succeeds under all offsets, and the complete model sorts arbitrary inputs correctly.

### Missing observations

If **n** observations occupy distinct cells among **n + g** consecutive source cells of width **D**, then **gD ≤ n** guarantees that every permutation takes the fast path. The fitted width can rise to **D + 1**. A triple still cannot fit. The guarantee is sharp across the full family. For every n ≥ 4, take D = 1 and the keys 0, 1, …, n − 2, 2n. One unit over budget, the fitted width is three and the first three keys collide. Both statements are machine checked in the [Lean proof](MeanWidthPairSort.lean).

Exactly at the bound, a shuffled series of 60,000 real meter timestamps with 1,000 observations omitted ran 1.47× as fast as the fastest tested matching baseline in C++ and 1.40× in Rust. Java was within one percent. Python and Ruby lost. Synthetic jitter inputs with the same guarantee completed the fast path and lost in every language. The [five-language companion panel](python/benchmarks/missing-cells/) includes all 900 additional timings and the scalar geometry checks.

## Verification and tests

Verify the proof from this directory with `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true MeanWidthPairSort.lean`. It imports only the standard library. The [recorded audit](python/paper/lean-audit.txt) identifies the foundational axioms. The native ports are tested against independent sorted outputs and checked for consistent fast-path decisions.

## Benchmarks and reproduction

- Benchmark and build instructions are available for [Python](../exact-slot-sort/python/benchmarks/README.md), [Java](../exact-slot-sort/java/benchmarks/README.md), [Rust](../exact-slot-sort/rust/benchmarks/README.md), [Ruby](../exact-slot-sort/ruby/benchmarks/README.md), and [C++](../exact-slot-sort/cpp/benchmarks/README.md). Each benchmark directory retains the original per-trial CSV.
- The [shared fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) rebuilds the common inputs. The [paper generator](../exact-slot-sort/python/paper/build_sort_papers.py) uses the recorded trials and the [editable study text](python/paper/study.json).

### Million-key workloads

The [large-input study](../exact-slot-sort/python/benchmarks/large-inputs/) covers 1,048,576 keys per input in Python, Java, Rust and Ruby. The seven families include real meter voltages, timestamps with jitter, full-width random words, duplicate-heavy unsigned extremes, and order-preserving encodings of signed integers, finite binary64 values and eight-byte ASCII identifiers. The encoded-key timings exclude encoding and decoding. The study checks the native value order independently. The [comparison table](../exact-slot-sort/python/benchmarks/large-inputs/comparison.csv) identifies the fastest measured compatible baseline for every family and language.

## Related work

Toussaint already studied extrema-derived equal-width bucket sorting. We treat this as a verified deterministic two-record specialization and a comparison of integer and dyadic fits. No universal speed or priority claim follows from the benchmark. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).
