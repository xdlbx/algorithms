# Twin-Bucket Sort

Removing the global collision budget on a compact binary grid. This is a sorting algorithm for unsigned 64-bit keys in memory. The public functions reorder the caller's sequence and return which route ran.

[Paper](Twin-Bucket-Sort.pdf) · [Lean proof](TwinBucketSort.lean) · [Release 0.1.0](https://github.com/xdlbx/algorithms/releases/tag/twin-bucket-sort-v0.1.0) · [Usage](#source-and-package-usage)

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

The language guides include a runnable source example, instructions for building and consuming a local package, and its tests. The distributed package version is **0.1.0**.

| Language | Use the source | Use the package |
| --- | --- | --- |
| Python | [Source example](python/README.md#source-usage) | [Local package](python/README.md#local-package-usage) |
| Java | [Source example](java/README.md#source-usage) | [Local package](java/README.md#local-package-usage) |
| Rust | [Source example](rust/README.md#source-usage) | [Local package](rust/README.md#local-package-usage) |
| Ruby | [Source example](ruby/README.md#source-usage) | [Local package](ruby/README.md#local-package-usage) |
| C++ | [Source example](cpp/README.md#source-usage) | [Local package](cpp/README.md#local-package-usage) |

## Version and installation

Version **0.1.0** uses the scoped tag `twin-bucket-sort-v0.1.0`. With access to this private repository, the [versioned release](https://github.com/xdlbx/algorithms/releases/tag/twin-bucket-sort-v0.1.0) supplies an offline ZIP with the wheel, gem, JAR, crate, paper, proof and checksums.

To check out exactly this version and install the Java artifact into your local Maven repository:

```sh
git clone --depth 1 --branch twin-bucket-sort-v0.1.0 git@github.com:xdlbx/algorithms.git algorithms-twin-bucket-sort-v0.1.0
git -C algorithms-twin-bucket-sort-v0.1.0 checkout --detach twin-bucket-sort-v0.1.0
git -C algorithms-twin-bucket-sort-v0.1.0 rev-parse HEAD
mvn -f algorithms-twin-bucket-sort-v0.1.0/sorting/twin-bucket-sort/java/pom.xml install
```

Install the Python package directly from its tagged monorepo subdirectory:

```sh
python -m pip install 'twin-bucket-sort @ git+ssh://git@github.com/xdlbx/algorithms.git@twin-bucket-sort-v0.1.0#subdirectory=sorting/twin-bucket-sort/python'
```

For a Rust consumer, add the tagged Git dependency under `[dependencies]` in Cargo.toml:

```toml
twin-bucket-sort = { git = "ssh://git@github.com/xdlbx/algorithms.git", tag = "twin-bucket-sort-v0.1.0", version = "=0.1.0" }
```

If Git can access the private repository over SSH and Cargo reports an SSH-agent authentication error, run `CARGO_NET_GIT_FETCH_WITH_CLI=true cargo build` in the consumer project. Cargo then uses the same Git executable and SSH configuration as the successful clone.

For a Ruby consumer, add the following to its Gemfile, then run `bundle install`:

```ruby
gem 'twin-bucket-sort', '= 0.1.0', git: 'ssh://git@github.com/xdlbx/algorithms.git',
    tag: 'twin-bucket-sort-v0.1.0', glob: 'sorting/twin-bucket-sort/ruby/*.gemspec'
```

See the [Python](python/README.md), [Java](java/README.md), [Ruby](ruby/README.md) and [Rust](rust/README.md) guides for public APIs, local builds and usage examples.

## How it works

For n >= 2 use s = bit_length((max-min) // n). Address q(x) = (x >> s) - (min >> s). Allocate B = q(max) + 1 buckets. Each bucket can hold two keys. A third insertion into the same bucket triggers native sorting of the original; otherwise scan the buckets and order each pair.

Every permutation of one jittered key per consecutive cell of power-of-two width D is accepted for n >= 4, with any common translation that keeps keys in range. The span recovers D. Two keys whose source indices differ by at least two are more than D units apart, so they cannot collide in the same width-D cell. At most n + 1 physical buckets are required.

## Verification and tests

Verify the proof from this directory with `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true TwinBucketSort.lean`. It imports only the standard library. The [recorded audit](python/paper/lean-audit.txt) identifies the foundational axioms. The native ports are tested against independent sorted outputs and checked for consistent fast-path decisions.

## Benchmarks and reproduction

- Benchmark and build instructions are available for [Python](../exact-slot-sort/python/benchmarks/README.md), [Java](../exact-slot-sort/java/benchmarks/README.md), [Rust](../exact-slot-sort/rust/benchmarks/README.md), [Ruby](../exact-slot-sort/ruby/benchmarks/README.md), and [C++](../exact-slot-sort/cpp/benchmarks/README.md). Each benchmark directory retains the original per-trial CSV.
- The [shared fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) rebuilds the common inputs. The [paper generator](../exact-slot-sort/python/paper/build_sort_papers.py) uses the recorded trials and the [editable study text](python/paper/study.json).

### Million-key workloads

The [large-input study](../exact-slot-sort/python/benchmarks/large-inputs/) covers 1,048,576 keys per input in Python, Java, Rust and Ruby. The seven families include real meter voltages, timestamps with jitter, full-width random words, duplicate-heavy unsigned extremes, and order-preserving encodings of signed integers, finite binary64 values and eight-byte ASCII identifiers. The encoded-key timings exclude encoding and decoding. The study checks the native value order independently. The [comparison table](../exact-slot-sort/python/benchmarks/large-inputs/comparison.csv) identifies the fastest measured compatible baseline for every family and language.

## Related work

This is fixed-capacity distribution sorting. Previous interpolation and learned sorters already distribute numerical keys to ordered buckets. The contribution is an explicit phase-robust input family, a verified finite-space bound, and a five-language cost comparison. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).
