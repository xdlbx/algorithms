# Peak Pair Profile

[![CC0 1.0 Universal for original work](../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![Algorithm proofs checked by Lean 4.36.0](../../sorting/exact-slot-sort/python/paper/badges/lean-4.36.0.svg)](../../sorting/exact-slot-sort/python/paper/badges/lean-receipt.json) [![Native source tests on six platforms](../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../sorting/exact-slot-sort/python/release/platforms/matrix.md#peak-pair-profile)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only in all six languages.** Ruby ZJIT passed the pure-Ruby comparison on 20,000 Google job submissions at five-second width. Compiled aligned-bin and threshold-window controls called from Ruby then won all 32 block/worker comparisons. Peak Pair took 6.44–8.69× their time across the four paired medians, including conversion.
>
> [Compiled controls and Ruby boundary](ruby/benchmarks/native-challenge/bridge.cpp) · [Timings](ruby/benchmarks/native-challenge/worker-1.csv) · [All four medians](ruby/benchmarks/native-challenge/README.md)
<!-- /performance-verdict -->

[Original code, proof and paper are free to reuse under CC0.](../../README.md#reuse)

## What problem does this solve?

An analyst wants to know whether a reported burst depends on where the reporting minute starts. Shift the entire nonoverlapping grid one tick at a time and count the offsets giving each busiest-bin size.

Pickups at seconds `[59, 60, 61]` with width 60 give `[(2, 2), (3, 58)]`. Offsets 0 and 1 split the pickups and give a peak of two. The other 58 keep all three together. A rolling-window maximum gives three, while this profile also shows how often that peak appears. The benchmarks use recorded pickups and cluster submissions. [NYC TLC trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [Workload definitions](python/benchmarks/corpus/)

[Paper](Peak-Pair-Profile.pdf) · [Lean proof](PeakPairProfile.lean) · [Release decisions](#version-and-installation) · [Usage](#source-and-package-usage)

## Performance comparisons

[![Paired confirmation speedups by language and case](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Above 1× favors the candidate. Each cell shows the lower of the two confirmation-worker median speedups against the fastest competing method. The original qualification rule required a win on every paired input and at least 10% lower median time in each stage. [Chart values and all runtime rows](python/paper/comparisons.csv)

Google’s cluster trace is available under Creative Commons Attribution 4.0. The taxi pickup times come from the New York City Taxi and Limousine Commission’s public trip records. [Source credits, transformations and reuse](python/benchmarks/corpus/README.md#sources-and-reuse)

At 60 seconds, CRuby won all 32 comparisons in the original Ruby-only taxi panel under the current strict-win rule. Later panels used the same Ruby array entry point and included native Ruby-facing controls. Peak Pair lost all 64 date-and-worker comparisons across those panels and remains research only. [Catalog reassessment and raw replay](../../prioritization/research-queue/audits/2026-11-29-catalog-review.md#refinements-and-counterexamples)

## Source and package usage

Runnable examples and installation instructions by language. [Python](python/README.md) · [Java](java/README.md) · [Rust](rust/README.md) · [Ruby](ruby/README.md) · [C++](cpp/README.md) · [Go](go/README.md)

<details>
<summary>Direct source, local package and pinned GitHub links</summary>

| Language | Direct source | Package | GitHub dependency |
|---|---|---|---|
| Python | [Source and tests](python/README.md#source-usage) | [Local installation](python/README.md#local-package-usage) | [Pinned installation](python/README.md#install-from-github) |
| Java | [Source and tests](java/README.md#source-usage) | [Local installation](java/README.md#local-package-usage) | [Pinned installation](java/README.md#install-from-github) |
| Rust | [Source and tests](rust/README.md#source-usage) | [Local installation](rust/README.md#local-package-usage) | [Pinned installation](rust/README.md#install-from-github) |
| Ruby | [Source and tests](ruby/README.md#source-usage) | [Local installation](ruby/README.md#local-package-usage) | [Pinned installation](ruby/README.md#install-from-github) |
| C++ | [Source and tests](cpp/README.md#source-usage) | [Local installation](cpp/README.md#local-package-usage) | [Pinned installation](cpp/README.md#install-from-github) |
| Go | [Source and tests](go/README.md#source-usage) | [Local installation](go/README.md#local-package-usage) | [Pinned installation](go/README.md#install-from-github) |

</details>

## Version and installation

All implementations are available as research source. None qualified for a versioned performance release.

<details>
<summary>Full release decision and evidence for each language</summary>

| Language | Release | Decision |
|---|---|---|
| Python | Research only | CPython missed the four-arm gate on all six settings, including the NumPy competitors. |
| Java | Research only | No public cell passed. A two-burst synthetic family passed both workers at 8,192 keys. |
| Rust | Research only | The rank-sector package failed all six settings. Its best worst-arm median was 1.087 times its fastest rival. |
| Ruby | Research only | ZJIT passed the all-Ruby five-second job-stream comparison. The compiled challenger beat it on every one of the 16 inputs in each worker. |
| C++ | Research only | The packaged rank method failed the public gate at all six settings. A residue histogram led the compact taxi cells. |
| Go | Research only | Go won 4 of 192 paired measurements. None of six settings qualified. Removing the two later dense-raster controls gave the same result. |

Independent algorithms determine the release gate. Timing tables retain same-algorithm implementation variants, including those faster than the selected implementation. Each released language uses its own annotated tag and checked offline ZIP. Unreleased revisions can be pinned by full Git commit. [Machine-readable eligibility](python/paper/eligibility.json)

</details>

## How it works

A shifted bin receives the suffix of one original bin and the prefix of its neighbor. A lower bound on the peak lets the algorithm skip pairs that cannot change the answer.

<details>
<summary>Rank sampling, worked calculation and time bounds</summary>

A shifted bin has the suffix of one aligned bin and the prefix of its successor. Any m sorted events in a span d meet at most 1+ceil(d/w) shifted bins, furnishing a lower bound on their largest load. Deterministic rank samples give such bounds without scanning the entire sequence. A marked run of L+1 consecutive events intersects every possible overload. Binary searches recover neighboring bin boundaries. Some ports also prune a phase interval when its upper load cannot exceed an already certified lower load.

At width 3, events [0, 0, 1, 3] give peaks 3, 2 and 3 at phases 0, 1 and 2. The returned histogram is [(2,1),(3,2)]. Exactly one origin accommodates capacity 2, and all three accommodate capacity 3.

The mark list has floor(n/(L+1)) entries and identifies at most twice as many aligned pairs before deduplication. Discovery uses random access and binary search. Remaining costs depend on events, phase sectors and the envelope representation. A broad survivor set can take longer than a direct sweep. The complete output contains at most min(n+1,w) entries.

</details>

## Verification and tests

From this directory run `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true PeakPairProfile.lean`. The language guides contain runnable tests. The Python and Ruby modules reached 100% of measured executable lines and branches, with Minitest and RSpec each instrumented independently. The native kernels have separate differential tests. [Coverage counts](python/paper/test-coverage.csv) · [Reproduce the coverage runs](../../sorting/exact-slot-sort/python/paper/INTERVAL-TESTS.md). The exact mathematical result and the empirical performance decision have separate evidence. [Lean dependency audit](python/paper/lean-audit.txt)

## Benchmarks and reproduction

[Public corpus and oracle recipes](python/benchmarks/corpus/) · [Python and Ruby trials](python/benchmarks/interpreted/) · [ZJIT compiled comparison](ruby/benchmarks/native-challenge/) · [Native study](python/benchmarks/native/) · [Rust study](python/benchmarks/rust-study/) · [Go study](python/benchmarks/go-study/) · [Paper and figure builder](../../sorting/exact-slot-sort/python/paper/build_interval_studies.py)

<details>
<summary>Study design, source splits and runtime panels</summary>

Use 20,000 unrounded submitted jobs in each of 16 Google cluster blocks at widths of 1, 5 and 60 seconds, plus 32,768 taxi pickups per date on eight February and eight October 2019 source days at widths of 60, 300 and 900 seconds. Each public query has two independent construction oracles. The taxi set also has a physical phase-by-phase check. Two fresh timing workers reuse the same independent groups.

CPython, PyPy, Cython, the CRuby interpreter, YJIT and ZJIT each ran two fresh workers over all 96 public queries. ZJIT recorded a managed-Ruby win at five-second job bins. In the compiled follow-up, its candidate/fastest ratios ranged from 6.44 to 8.69 across the four arm/worker medians. Cython compiled the candidate module and shared helpers. Unrelated Python control code remained interpreted; NumPy used compiled code.

</details>

## Related work

The scalar scan statistic is the largest possible window population across positions. Its distribution by grid phase contains additional information. Sweeping chronological window-count plateaus and folding them modulo the width supplied a strong independent exact competitor. Rank reduction alone was insufficient for a general language release.

[Bose et al., Translating a Regular Grid over a Point Set](https://cglab.ca/~morin/publications/facility/placement-cgta.pdf) · [Haussler and Welzl (1987), epsilon-nets and simplex range queries](https://doi.org/10.1007/BF02187876) · [Naus (1965), the largest cluster of points on a line](https://doi.org/10.1080/01621459.1965.10480810) · [NYC TLC trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [Google cluster trace](https://github.com/google/cluster-data/blob/master/ClusterData2011_2.md)
