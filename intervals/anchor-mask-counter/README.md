# Anchor Mask Counter

Count the grid offsets that keep every bin at or below a chosen capacity. The input is a sorted sequence of unsigned 64-bit coordinates. A close pair can restrict a grid with billions of offsets to at most 64 candidates, which the algorithm tracks in a single word.

[Paper](Anchor-Mask-Counter.pdf) · [Lean proof](AnchorMaskCounter.lean) · [Release decisions](#version-and-installation) · [Usage](#source-and-package-usage)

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

Each guide includes a direct-source example, a local package build and runnable tests. All tested implementations retain their source, including those without a release.

| Language | Source | Local package |
|---|---|---|
| Python | [Example](python/README.md#source-usage) | [Build and use](python/README.md#local-package-usage) |
| Java | [Example](java/README.md#source-usage) | [Build and use](java/README.md#local-package-usage) |
| Rust | [Example](rust/README.md#source-usage) | [Build and use](rust/README.md#local-package-usage) |
| Ruby | [Example](ruby/README.md#source-usage) | [Build and use](ruby/README.md#local-package-usage) |

## Version and installation

For each input, we measure the fraction of time saved against its fastest eligible same-contract competitor. The median must reach **10%** on a named workload, both in the initial study and in independent confirmation. This audit also requires every confirmation pair to favor the candidate in the qualifying operating mode. Each version pin names one implementation.

| Language | Decision | Benchmark finding |
|---|---|---|
| Python | Research only | On ordinary alternating exclusions at 8,192 keys the fresh median fastest-control/candidate ratio was 0.606x with 0/8 winning pairs. |
| Java | [0.1.1](https://github.com/xdlbx/algorithms/releases/tag/anchor-mask-counter-java-v0.1.1) | Warm JVM, ordinary alternating exclusions at 8,192 and 65,536 keys. Across three processes all 48 inputs won. Each process saved 14.0–16.3% median time across the two sizes. Short warm-up lost the first observation at both sizes. |
| Rust | Research only | On ordinary alternating exclusions at 8,192 keys the fresh median fastest-control/candidate ratio was 0.973x with 2/8 winning pairs. |
| Ruby | Research only | On ordinary alternating exclusions at 8,192 keys the fresh median fastest-control/candidate ratio was 0.958x with 1/8 winning pairs. The original Ruby lead did not replicate. |

[Paired timings and decision method](../phase-window-counter/python/benchmarks/release-qualification/) · [Machine-readable decisions](python/paper/eligibility.json) · [Language coverage](../../sorting/exact-slot-sort/python/release/language-roster/) · [Python and Ruby execution modes](../../sorting/exact-slot-sort/python/benchmarks/runtime-modes/)

Each release ZIP contains one language package with its paper, proof, usage instructions and checksums. Select the version in the table to download it. To pin a source checkout, use a language-specific tag.

```sh
git clone --depth 1 --branch anchor-mask-counter-java-v0.1.1 git@github.com:xdlbx/algorithms.git
cd algorithms/intervals/anchor-mask-counter/java
```

## How it works

For grid width **w**, capacity **c**, and phase **p**, key **x** belongs to bin ⌊(x − p)/w⌋. With sorted keys, no bin exceeds capacity exactly when every pair `keys[i], keys[i+c]` has a grid boundary in the interval **(xᵢ, xᵢ₊꜀]**. A zero gap rules out every phase. A gap at least as large as the width permits every phase for that pair.

For widths up to 64, one bit represents each phase. For larger widths, a positive gap **d ≤ 64** identifies at most **d** candidates. Rotate the coordinate system so the first residue after the left endpoint is bit zero. Each subsequent constraint permits an ordinary or wrapping run of bits. Intersect the live word with those runs and count the surviving bits. While seeking a witness the implementation also intersects broad ordinary windows and exits if they contradict. When no witness exists it finishes the prior interval method using the bounds already computed.

For example, at width 100 and capacity one, the sorted keys `[98, 102, 300, 399]` admit **three** offsets. The first pair allows `99, 0, 1, 2`. The last pair removes `0`.

### How much must an exact stream remember?

For any **1 ≤ d < w**, all **2ᵈ** survivor patterns can occur on sorted, equal-length prefixes. Two more coordinates can test whether any chosen bit survived. Thus an exact deterministic one-pass counter needs at least **d bits** of state on this family, even if it only returns the final count. The construction fits in unsigned 64-bit coordinates whenever **(3 + 4d)w + d ≤ 2⁶⁴ − 1**. The packaged array implementation can revisit keys. [Proof and construction](AnchorMaskCounter.lean).

## Verification and tests

Run `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true AnchorMaskCounter.lean` from this directory. The [audit](python/paper/lean-audit.txt) records the theorem dependencies. The reference connects 64-bit masking, clipped shifts and population count to exhaustive occupancy counting.

Each public implementation passed 12,760 occupancy-oracle cases. An additional [survivor-pattern corpus](python/benchmarks/patterns/) checks all small masks and sampled full 64-bit masks on all four ports, including coordinates near the unsigned maximum. The language guides give runnable source and package examples.

[Full-output correctness corpus, commands and per-port results](../phase-window-counter/python/benchmarks/correctness-corpus/).

[Ruby behavior suite](../../sorting/exact-slot-sort/ruby/acceptance/) · [Minitest and RSpec coverage](../../sorting/exact-slot-sort/ruby/test_support/) · [unittest and pytest coverage](../../sorting/exact-slot-sort/python/benchmarks/python-coverage/) · [Compiled-language coverage](../../sorting/exact-slot-sort/python/benchmarks/correctness-corpus/compiled-coverage.csv)

## Benchmarks and reproduction

The [primary protocol](python/benchmarks/README.md) covers 12 families at 1,024 and 8,192 keys and four families at 1,048,576. Synthetic workloads exercise early and late witnesses, ordinary and wrapping arcs, broad fallback, duplicate clusters and impossible queries. Two settings use real household meter timestamps. Inputs are presorted in every method. The [independent interior-hole panel](python/benchmarks/interior-holes/) compares alternating versus contiguous excluded phases at the same width, witness length and final count.

The [paper and figure generator](python/paper/build_paper.py) checks all reported medians and primary ratios against the retained per-trial files. It uses the collection’s shared paper and chart layouts.

## Related work

The [Phase Window Counter](../phase-window-counter/) supplies the capacity-to-interval reduction and wide-case fallback. Adaptive set intersection, word-level bitsets, interval union, and Index-style streaming lower bounds are established techniques. The paper distinguishes these ingredients from the short-pair construction and its measured tradeoffs. [Adaptive set intersections](https://cs.uwaterloo.ca/~alopez-o/cspap/adaptive_set/) · [Bitsets and population counting](https://arxiv.org/abs/1611.07612) · [One-way communication](https://theory.stanford.edu/~tim/w15/l/l2.pdf).
