# Anchor Mask Counter

[![CC0 1.0 Universal for original work](../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![Algorithm proofs checked by Lean 4.36.0](../../sorting/exact-slot-sort/python/paper/badges/lean-4.36.0.svg)](../../sorting/exact-slot-sort/python/paper/badges/lean-receipt.json) [![Native source tests on six platforms](../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../sorting/exact-slot-sort/python/release/platforms/matrix.md#anchor-mask-counter)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only in all five languages.** On 61-second UCI meter bins, Java saved 41.1% and 30.6% at the two paired medians but lost one discovery month. Two fresh JVMs also lost January 2009. The first confirmation month took 0.397 µs versus 0.628 µs for the dense difference array.
>
> [Java dense difference array](../phase-window-counter/java/PhaseBench.java#L65) · [Timings](../phase-window-counter/python/benchmarks/public-workloads/results/summary.csv) · [Monthly timings](../phase-window-counter/python/benchmarks/public-workloads/results/paired.csv) · [Fresh JVMs and months](../phase-window-counter/python/benchmarks/public-workloads/near-wins/README.md)
<!-- /performance-verdict -->

[Original code, proof and paper are free to reuse under CC0.](../../README.md#reuse)

## What problem does this solve?

A batch processor may have a two-event limit. How many ways can it align one-second batches so every batch stays within that limit?

For arrivals at millisecond ticks `[1000, 1002, 1005]`, the answer is **5**. Offsets 1 through 5 place a boundary within the burst. Offset 0 puts all three in `[1000, 2000)`. The result counts valid alignments. [1000, 2000)`. The result counts usable alignments. Choosing one specific alignment would require recovering its offset. [Worked benchmark inputs and controls](python/benchmarks/)

[Paper](Anchor-Mask-Counter.pdf) · [Lean proof](AnchorMaskCounter.lean) · [Release decisions](#version-and-installation) · [Usage](#source-and-package-usage)

## Performance comparisons

[![Anchor Mask Counter against the fastest eligible baseline in each language and scenario](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

The chart shows all twelve workload families at 8,192 keys. Each cell names the fastest eligible control by median time and shows the median of the five paired baseline/candidate time ratios. Ratios above one favor Anchor Mask Counter. Gray identifies a timing-sensitive comparison. [Exact chart values](python/paper/readme-comparison.csv) · [All scenarios](python/benchmarks/comparison.csv) · [Run protocol](python/benchmarks/README.md).

<details>
<summary>Million-key timings, synthetic workload detail and early prototype</summary>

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

The first Python prototype spent 75.2 ms on a million-key query whose first two restrictive windows already contradicted each other. Fusing the contradiction check into discovery reduced the tested implementation’s median to 0.86 µs on those inputs. This is a before/after diagnostic with different timing batches. [Original scout and trial data](python/benchmarks/discovery-pilot/) · [Final measurements](python/benchmarks/timings.csv).
<!-- findings:end -->

</details>

### Go performance

None of the 28 primary or eight interior-hole cells met the Go release rule against the full interval-control panel.

[![Paired timings for the first full Go comparison panel](go/study/go-intervals.png)](go/study/go-intervals.png)

[Study and raw trials](go/study/)

<!-- public-workloads:start -->

### Published benchmark workloads

[![Elapsed time on public meter and earthquake event windows](python/paper/public-workloads.png)](python/paper/public-workloads.png)

0 of five language implementations qualified on at least one of the eight public event queries. For each source we took six discovery and six independent confirmation months, selected 256 chronological events per month and tested four bin-width and capacity settings. An independent oracle enumerated every offset and counted the actual events per bin. All five implementations ran on the same windows. The chart shows confirmation savings against the fastest competing method on each month.

The event archives were collected independently. We designed the capacity queries because we have not identified a maintained reference suite for this exact counting problem. [Protocol, fixtures, checks and results](../phase-window-counter/python/benchmarks/public-workloads/) · [Source hashes](../phase-window-counter/python/benchmarks/public-workloads/source-digests.csv) · [Per-language results](../phase-window-counter/python/benchmarks/public-workloads/results/summary.csv)

On 61-second household-meter bins at capacity one, warmed Java saved 41.1% median time in discovery and 30.6% in confirmation. One of the six discovery months lost. Two fresh Java processes repeated the median gain on new 2009 and 2010 records, but January 2009 was slower in both. [Follow-up on twelve new months](../phase-window-counter/python/benchmarks/public-workloads/near-wins/)

<!-- public-workloads:end -->

## Source and package usage

Runnable examples and installation instructions by language. [Python](python/README.md) · [Java](java/README.md) · [Rust](rust/README.md) · [Ruby](ruby/README.md) · [Go](go/README.md)

<details>
<summary>Direct source, local package and pinned GitHub links</summary>

| Language | Source | Local package | GitHub dependency |
|---|---|---|---|
| Python | [Example](python/README.md#source-usage) | [Build and use](python/README.md#local-package-usage) | [Pinned installation](python/README.md#install-from-github) |
| Java | [Example](java/README.md#source-usage) | [Build and use](java/README.md#local-package-usage) | [Pinned installation](java/README.md#install-from-github) |
| Rust | [Example](rust/README.md#source-usage) | [Build and use](rust/README.md#local-package-usage) | [Pinned installation](rust/README.md#install-from-github) |
| Ruby | [Example](ruby/README.md#source-usage) | [Build and use](ruby/README.md#local-package-usage) | [Pinned installation](ruby/README.md#install-from-github) |
| Go | [Example](go/README.md#source-usage) | [Build and use](go/README.md#local-package-usage) | [Pinned installation](go/README.md#install-from-github) |

</details>

## Version and installation

All implementations are available as research source. None qualified for a versioned performance release.

<details>
<summary>Full release decision and evidence for each language</summary>

| Language | Decision | Public workload evidence |
|---|---|---|
| Python | Research only | Across eight public event queries, 0 met the paired rule in discovery and 0 in confirmation. No query passed both panels. |
| Java | Research only | The warmed JVM saved 41.1% and 30.6% on 61s meter bins, with 5/6 and 6/6 winning months. No public query passed both panels. |
| Rust | Research only | Across eight public event queries, 1 met the paired rule in discovery and 0 in confirmation. No query passed both panels. |
| Ruby | Research only | Across eight public event queries, 0 met the paired rule in discovery and 0 in confirmation. No query passed both panels. |
| Go | Research only | Across eight public event queries, 1 met the paired rule in discovery and 0 in confirmation. No query passed both panels. |

Qualification requires a 10% median reduction against the fastest eligible control on a relevant public workload in both discovery and independent confirmation. Six distinct calendar months per panel must all favor the candidate. The measured studies use a fresh worker to check provisional wins.

</details>

[Public application benchmarks](../phase-window-counter/python/benchmarks/public-workloads/) · [Earlier synthetic comparisons](../phase-window-counter/python/benchmarks/release-qualification/) · [Machine-readable decisions](python/paper/eligibility.json)

## How it works

When a short burst leaves at most 64 possible offsets, the implementation can track them in one machine word. A wider case uses the Phase Window approach.

<details>
<summary>Mask construction, fallback and example</summary>

For grid width **w**, capacity **c**, and phase **p**, key **x** belongs to bin ⌊(x − p)/w⌋. With sorted keys, no bin exceeds capacity exactly when every pair `keys[i], keys[i+c]` has a grid boundary in the interval **(xᵢ, xᵢ₊꜀]**. A zero gap rules out every phase. A gap at least as large as the width permits every phase for that pair.

For widths up to 64, one bit represents each phase. For larger widths, a positive gap **d ≤ 64** identifies at most **d** candidates. Rotate the coordinate system so the first residue after the left endpoint is bit zero. Each subsequent constraint permits an ordinary or wrapping run of bits. Intersect the live word with those runs and count the surviving bits. While seeking a witness the implementation also intersects broad ordinary windows and exits if they contradict. When no witness exists it finishes the prior interval method using the bounds already computed.

For example, at width 100 and capacity one, the sorted keys `[98, 102, 300, 399]` admit **three** offsets. The first pair allows `99, 0, 1, 2`. The last pair removes `0`.

</details>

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

Bose, van Kreveld, Maheshwari, Morin and Morrison study translations of a square grid over planar points, including finding a placement that avoids overoccupied cells. Here the output is the count of feasible integer offsets in one dimension. [Translating a Regular Grid over a Point Set](https://cglab.ca/~morin/publications/facility/placement-cgta.pdf)
