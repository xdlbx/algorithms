# Exact Slot Sort

A five-language replication of a checked rank prediction. This is a sorting algorithm for unsigned 64-bit keys in memory. The public functions reorder the caller's sequence and return which route ran.

[Paper](Exact-Slot-Sort.pdf) · [Lean proof](ExactSlotSort.lean) · [Release 0.1.0](https://github.com/xdlbx/algorithms/releases/tag/exact-slot-sort-v0.1.0) · [Usage](#source-and-package-usage)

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

Version **0.1.0** uses the scoped tag `exact-slot-sort-v0.1.0`. With access to this private repository, the [versioned release](https://github.com/xdlbx/algorithms/releases/tag/exact-slot-sort-v0.1.0) supplies an offline ZIP with the wheel, gem, JAR, crate, paper, proof and checksums.

To check out exactly this version and install the Java artifact into your local Maven repository:

```sh
git clone --depth 1 --branch exact-slot-sort-v0.1.0 git@github.com:xdlbx/algorithms.git algorithms-exact-slot-sort-v0.1.0
git -C algorithms-exact-slot-sort-v0.1.0 checkout --detach exact-slot-sort-v0.1.0
git -C algorithms-exact-slot-sort-v0.1.0 rev-parse HEAD
mvn -f algorithms-exact-slot-sort-v0.1.0/sorting/exact-slot-sort/java/pom.xml install
```

Install the Python package directly from its tagged monorepo subdirectory:

```sh
python -m pip install 'exact-slot-sort @ git+ssh://git@github.com/xdlbx/algorithms.git@exact-slot-sort-v0.1.0#subdirectory=sorting/exact-slot-sort/python'
```

For a Rust consumer, add the tagged Git dependency under `[dependencies]` in Cargo.toml:

```toml
exact-slot-sort = { git = "ssh://git@github.com/xdlbx/algorithms.git", tag = "exact-slot-sort-v0.1.0", version = "=0.1.0" }
```

If Git can access the private repository over SSH and Cargo reports an SSH-agent authentication error, run `CARGO_NET_GIT_FETCH_WITH_CLI=true cargo build` in the consumer project. Cargo then uses the same Git executable and SSH configuration as the successful clone.

For a Ruby consumer, add the following to its Gemfile, then run `bundle install`:

```ruby
gem 'exact-slot-sort', '= 0.1.0', git: 'ssh://git@github.com/xdlbx/algorithms.git',
    tag: 'exact-slot-sort-v0.1.0', glob: 'sorting/exact-slot-sort/ruby/*.gemspec'
```

See the [Python](python/README.md), [Java](java/README.md), [Ruby](ruby/README.md) and [Rust](rust/README.md) guides for public APIs, local builds and usage examples.

## How it works

For n >= 2 compute R = max - min and s = bit_length(R // n). Define q(x) = (x >> s) - (min >> s). Require q(max) = n - 1. Keep one slot per predicted rank. Any repeated rank rejects the attempt and the original array is sorted with the language fallback.

Successful placement is equivalent to the predicted ranks forming a permutation of 0 through n - 1. A monotone predictor then yields the keys in strictly increasing order. For n >= 4, one key anywhere in each consecutive binary-aligned cell of width 2^s is sufficient to recover s from the extrema. All input permutations qualify.

## Verification and tests

Verify the proof from this directory with `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true ExactSlotSort.lean`. It imports only the standard library. The [recorded audit](python/paper/lean-audit.txt) identifies the foundational axioms. The native ports are tested against independent sorted outputs and checked for consistent fast-path decisions.

## Benchmarks and reproduction

- Benchmark and build instructions are available for [Python](../exact-slot-sort/python/benchmarks/README.md), [Java](../exact-slot-sort/java/benchmarks/README.md), [Rust](../exact-slot-sort/rust/benchmarks/README.md), [Ruby](../exact-slot-sort/ruby/benchmarks/README.md), and [C++](../exact-slot-sort/cpp/benchmarks/README.md). Each benchmark directory retains the original per-trial CSV.
- The [shared fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) rebuilds the common inputs. The [paper generator](../exact-slot-sort/python/paper/build_sort_papers.py) uses the recorded trials and the [editable study text](python/paper/study.json).

### Million-key workloads

The [large-input study](python/benchmarks/large-inputs/) covers 1,048,576 keys per input in Python, Java, Rust and Ruby. The seven families include real meter voltages, timestamps with jitter, full-width random words, duplicate-heavy unsigned extremes, and order-preserving encodings of signed integers, finite binary64 values and eight-byte ASCII identifiers. The encoded-key timings exclude encoding and decoding. The study checks the native value order independently. The [comparison table](python/benchmarks/large-inputs/comparison.csv) identifies the fastest measured compatible baseline for every family and language.

## Related work

This is a deterministic specialization of address-calculation sorting. Isaac and Singleton and the later predicted-position scatter of Kristo et al. establish the broader idea. The new material here is the replication, its per-language costs and the joined formal evidence from the original study. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).
