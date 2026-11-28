# Anchor Mask Counter

Count the grid offsets that keep every bin at or below a chosen capacity. The input is a sorted sequence of unsigned 64-bit coordinates. A close pair can restrict a grid with billions of offsets to at most 64 candidates, which the algorithm tracks in a single word.

[Paper](Anchor-Mask-Counter.pdf) · [Lean proof](AnchorMaskCounter.lean) · [Release 0.1.0](https://github.com/xdlbx/algorithms/releases/tag/anchor-mask-counter-v0.1.0) · [Usage](#source-and-package-usage)

## Performance comparisons

[![Anchor Mask Counter against the fastest eligible baseline in each language and scenario](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

The chart shows all twelve workload families at 8,192 keys. Each cell names the fastest eligible control by median time and shows the median of the five paired baseline/candidate time ratios. Ratios above one favor Anchor Mask Counter. Gray identifies a timing-sensitive comparison. [Exact chart values](python/paper/readme-comparison.csv) · [All scenarios](python/benchmarks/comparison.csv) · [Run protocol](python/benchmarks/README.md).

<!-- findings:start -->
At **1,048,576 keys** with an early wrapping witness, the grid has 4,294,967,311 possible offsets and the first short pair leaves eight. Times below include discovery and the full count. Both ratio columns are medians over five paired inputs.

| Language | Anchor Mask (ms) | Fastest control (ms) | Fastest control | Control / Anchor | Previous counter / Anchor |
| --- | ---: | ---: | --- | ---: | ---: |
| Python | 309.638 | 181.847 | Projected difference | 0.59× | 2.90× |
| Java | 1.473 | 1.180 | Projected difference | 0.80× | 82.49× |
| Rust | 1.719 | 1.189 | Projected difference | 0.70× | 8.12× |
| Ruby | 405.707 | 298.507 | Projected difference | 0.76× | 5.26× |

Across the primary panel, the candidate had a lower paired time than the fastest eligible baseline in **7 of 77 timing-resolved cells**. The independent 64-offset panel fixed the answer at 32 and varied whether the excluded positions alternated or formed a contiguous edge. It won 4 of 32 timing-resolved cells there. [Full primary comparison](python/benchmarks/comparison.csv) · [Interior-hole comparison](python/benchmarks/interior-holes/comparison.csv).

The reproducible advantage was narrow. With an ordinary 64-phase anchor and alternating holes, Java at 65,536 keys ran **1.17×** as fast as its strongest control and Ruby at 8,192 ran **1.32×**. Both won on all five measured fixtures. All contiguous-hole conditions favored a baseline. No timing-resolved primary cell beat its fastest control on all five fixtures.

The first Python prototype spent 75.2 ms on a million-key query whose first two restrictive windows already contradicted each other. Fusing the contradiction check into discovery reduced the released implementation’s median to 0.86 µs on those inputs. This is a before/after diagnostic with different timing batches. [Original scout and trial data](python/benchmarks/discovery-pilot/) · [Final measurements](python/benchmarks/timings.csv).
<!-- findings:end -->

## Source and package usage

The language guides include a runnable source example, instructions for building and consuming a local package, and its tests. The distributed package version is **0.1.0**.

| Language | Use the source | Use the package |
| --- | --- | --- |
| Python | [Source example](python/README.md#source-usage) | [Local package](python/README.md#local-package-usage) |
| Java | [Source example](java/README.md#source-usage) | [Local package](java/README.md#local-package-usage) |
| Rust | [Source example](rust/README.md#source-usage) | [Local package](rust/README.md#local-package-usage) |
| Ruby | [Source example](ruby/README.md#source-usage) | [Local package](ruby/README.md#local-package-usage) |

## Version and installation

Version **0.1.0** uses the scoped tag `anchor-mask-counter-v0.1.0`. With access to this private repository, the [versioned release](https://github.com/xdlbx/algorithms/releases/tag/anchor-mask-counter-v0.1.0) supplies an offline ZIP with the wheel, gem, JAR, crate, paper, proof and checksums.

To check out exactly this version and install the Java artifact into your local Maven repository:

```sh
git clone --depth 1 --branch anchor-mask-counter-v0.1.0 git@github.com:xdlbx/algorithms.git algorithms-anchor-mask-counter-v0.1.0
git -C algorithms-anchor-mask-counter-v0.1.0 checkout --detach anchor-mask-counter-v0.1.0
git -C algorithms-anchor-mask-counter-v0.1.0 rev-parse HEAD
mvn -f algorithms-anchor-mask-counter-v0.1.0/intervals/anchor-mask-counter/java/pom.xml install
```

Install the Python package directly from its tagged monorepo subdirectory:

```sh
python -m pip install 'anchor-mask-counter @ git+ssh://git@github.com/xdlbx/algorithms.git@anchor-mask-counter-v0.1.0#subdirectory=intervals/anchor-mask-counter/python'
```

For a Rust consumer, add the tagged Git dependency under `[dependencies]` in Cargo.toml:

```toml
anchor-mask-counter = { git = "ssh://git@github.com/xdlbx/algorithms.git", tag = "anchor-mask-counter-v0.1.0", version = "=0.1.0" }
```

If Git can access the private repository over SSH and Cargo reports an SSH-agent authentication error, run `CARGO_NET_GIT_FETCH_WITH_CLI=true cargo build` in the consumer project. Cargo then uses the same Git executable and SSH configuration as the successful clone.

For a Ruby consumer, add the following to its Gemfile, then run `bundle install`:

```ruby
gem 'anchor-mask-counter', '= 0.1.0', git: 'ssh://git@github.com/xdlbx/algorithms.git',
    tag: 'anchor-mask-counter-v0.1.0', glob: 'intervals/anchor-mask-counter/ruby/*.gemspec'
```

See the [Python](python/README.md), [Java](java/README.md), [Ruby](ruby/README.md) and [Rust](rust/README.md) guides for public APIs, local builds and usage examples.

## How it works

For grid width **w**, capacity **c**, and phase **p**, key **x** belongs to bin ⌊(x − p)/w⌋. With sorted keys, no bin exceeds capacity exactly when every pair `keys[i], keys[i+c]` has a grid boundary in the interval **(xᵢ, xᵢ₊꜀]**. A zero gap rules out every phase. A gap at least as large as the width permits every phase for that pair.

For widths up to 64, one bit represents each phase. For larger widths, a positive gap **d ≤ 64** identifies at most **d** candidates. Rotate the coordinate system so the first residue after the left endpoint is bit zero. Each subsequent constraint permits an ordinary or wrapping run of bits. Intersect the live word with those runs and count the surviving bits. While seeking a witness the implementation also intersects broad ordinary windows and exits if they contradict. When no witness exists it finishes the prior interval method using the bounds already computed.

For example, at width 100 and capacity one, the sorted keys `[98, 102, 300, 399]` admit **three** offsets. The first pair allows `99, 0, 1, 2`. The last pair removes `0`.

### How much must an exact stream remember?

For any **1 ≤ d < w**, all **2ᵈ** survivor patterns can occur on sorted, equal-length prefixes. Two more coordinates can test whether any chosen bit survived. Thus an exact deterministic one-pass counter needs at least **d bits** of state on this family, even if it only returns the final count. The construction fits in unsigned 64-bit coordinates whenever **(3 + 4d)w + d ≤ 2⁶⁴ − 1**. The packaged array implementation can revisit keys. [Proof and construction](AnchorMaskCounter.lean).

## Verification and tests

Run `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true AnchorMaskCounter.lean` from this directory. The [audit](python/paper/lean-audit.txt) records the theorem dependencies. The reference connects 64-bit masking, clipped shifts and population count to exhaustive occupancy counting.

Each public implementation passed 12,760 occupancy-oracle cases. An additional [survivor-pattern corpus](python/benchmarks/patterns/) checks all small masks and sampled full 64-bit masks on all four ports, including coordinates near the unsigned maximum. The language guides give runnable source and package examples.

## Benchmarks and reproduction

The [primary protocol](python/benchmarks/README.md) covers 12 families at 1,024 and 8,192 keys and four families at 1,048,576. Synthetic workloads exercise early and late witnesses, ordinary and wrapping arcs, broad fallback, duplicate clusters and impossible queries. Two settings use real household meter timestamps. Inputs are presorted in every method. The [independent interior-hole panel](python/benchmarks/interior-holes/) compares alternating versus contiguous excluded phases at the same width, witness length and final count.

The [paper and figure generator](python/paper/build_paper.py) checks all reported medians and primary ratios against the retained per-trial files. It uses the collection’s shared paper and chart layouts.

## Related work

The [Phase Window Counter](../phase-window-counter/) supplies the capacity-to-interval reduction and wide-case fallback. Adaptive set intersection, word-level bitsets, interval union, and Index-style streaming lower bounds are established techniques. The paper distinguishes these ingredients from the short-pair construction and its measured tradeoffs. [Adaptive set intersections](https://cs.uwaterloo.ca/~alopez-o/cspap/adaptive_set/) · [Bitsets and population counting](https://arxiv.org/abs/1611.07612) · [One-way communication](https://theory.stanford.edu/~tim/w15/l/l2.pdf).
