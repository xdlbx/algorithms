# Cadence Fold Counter

[![CC0 1.0 Universal for original work](../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../README.md#reuse) [![Algorithm proofs checked by Lean 4.36.0](../../sorting/exact-slot-sort/python/paper/badges/lean-4.36.0.svg)](../../sorting/exact-slot-sort/python/paper/badges/lean-receipt.json) [![Native source tests on six platforms](../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../sorting/exact-slot-sort/python/release/platforms/matrix.md#cadence-fold-counter)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only in all six languages.** On eight held-out PhysioNet ECG records (2,048 beats, 640-tick bins, capacity six), CPython took 9.30× the fastest control’s time at the paired median in worker A. The span check led on seven records.
>
> [Python span check](python/benchmarks/recorded-holdout/cadence_controls.py#L64) · [Timings](python/benchmarks/recorded-holdout/summary.csv)
<!-- /performance-verdict -->

[Original code, proof and paper are free to reuse under CC0.](../../README.md#reuse)

## What problem does this solve?

A recorder’s ticks can drift against its reporting grid. Count the clock offsets that keep every fixed-width bin within a chosen capacity.

Given ticks `[0, 9, 18, 27]`, width 10 and capacity one, offsets 1 through 7 work, giving **7** valid alignments. The other offsets put either 0 and 9, 9 and 18, or 18 and 27 together. The ECG benchmark applies this occupancy question to observed beat timestamps. [PhysioNet beat records](https://physionet.org/content/nsrdb/1.0.0/) · [Held-out workload](python/benchmarks/prior/)

[Paper](Cadence-Fold-Counter.pdf) · [Lean proof](CadenceFoldCounter.lean) · [Release decisions](#version-and-installation) · [Usage](#source-and-package-usage)

## Performance comparisons

[![Paired confirmation speedups by language and case](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Above 1× favors the candidate. Each cell shows the lower of the two confirmation-worker median speedups against the fastest competing method. The original qualification rule required a win on every paired input and at least 10% lower median time in each stage. [Chart values and all runtime rows](python/paper/comparisons.csv)

The ECG results use PhysioNet’s MIT-BIH Normal Sinus Rhythm Database under the Open Data Commons Attribution License 1.0. The Google job trace and UCI meter readings use Creative Commons Attribution 4.0. [ECG database](https://doi.org/10.13026/C2NK5R) · [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/) · [All three sources, transformations and licenses](python/benchmarks/prior/README.md#data-sources-and-reuse)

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
| Python | Research only | CPython won 24 of 344 repeated held-out group comparisons. No complete setting passed in both processes. |
| Java | Research only | The warmed JVM failed the public rule in every complete held-out setting. Additional progression and drawdown controls overturned the initial synthetic leads. |
| Rust | Research only | No complete public setting passed. At ECG 640/6 the worst arm/worker median was 1.006 times the fastest competing time. |
| Ruby | Research only | CRuby won 15 of 344 repeated held-out group comparisons. No complete setting passed in both processes. |
| C++ | Research only | Neither fold passed a complete ECG or job-stream setting. Two synthetic leads disappeared under stronger controls. |
| Go | Research only | No complete public setting passed. At ECG 640/6 the worst arm/worker median was 1.005 times the fastest competing time. |

Independent algorithms determine the release gate. Timing tables retain same-algorithm implementation variants, including those faster than the selected implementation. Each released language uses its own annotated tag and checked offline ZIP. Unreleased revisions can be pinned by full Git commit. [Machine-readable eligibility](python/paper/eligibility.json)

</details>

## How it works

For a run of near-periodic events, several adjacent capacity restrictions can be folded into one forbidden interval of clock offsets.

<details>
<summary>Derivation, example and time bounds</summary>

Sorted keys x[i] satisfy the capacity limit at origin p exactly when the bins of x[i] and x[i+c] differ for all legal i. For one residue i modulo c, let z[k] = x[i+kc] - kw. The requirement is that floor((z[k]-p)/w) never decreases. During an excursion every rounded value must equal the rounded record until the next higher record. Its minimum is sufficient to check this condition. Splitting modular arcs where they wrap gives an ordinary interval-union problem.

With width 4, capacity 1 and events [0, 1, 5, 6], the pair [0, 1] requires phase 1 and [5, 6] requires phase 2. Their requirements are incompatible. A single maximum drawdown cannot distinguish these two phase locations.

For n input events and e nontrivial excursions, the sparse algorithm visits O(n) events and sorts O(e) endpoints, using O(e) scratch space and O(n + e log(e+1)) time. A bounded-width bitmap replaces endpoint sorting on small grids. The number of excursions can be linear. A high repetition rate alone does not guarantee compression or a speed advantage.

</details>

## Verification and tests

From this directory run `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true CadenceFoldCounter.lean`. The language guides contain runnable tests. The Python and Ruby modules reached 100% of measured executable lines and branches, with Minitest and RSpec each instrumented independently. The native kernels have separate differential tests. [Coverage counts](python/paper/test-coverage.csv) · [Reproduce the coverage runs](../../sorting/exact-slot-sort/python/paper/INTERVAL-TESTS.md). The exact mathematical result and the empirical performance decision have separate evidence. [Lean dependency audit](python/paper/lean-audit.txt)

## Benchmarks and reproduction

[Source groups and oracles](python/benchmarks/prior/) · [Python and Ruby timings](python/benchmarks/recorded-holdout/) · [C++ and Java study](python/benchmarks/native/) · [Rust and Go study](python/benchmarks/rust-go/) · [Paper and figure builder](../../sorting/exact-slot-sort/python/paper/build_interval_studies.py)

<details>
<summary>Study design, source splits and runtime panels</summary>

Source subjects and calendar records were split before native holdout timing. ECG uses 2,048 annotated beat ticks from each of 16 subjects. Google uses 256 selected job events from each of 16 disjoint shards. The later UCI panel contained six full discovery months and five full confirmation months. August supplied 236 of the required 256 readings and could only be used diagnostically. Synthetic progression challenges and older meter/earthquake results are retained separately.

Primary CPython and CRuby trials covered the entire held-out panel twice. The additional PyPy, Cython, YJIT, ZJIT and JRuby runs each covered three fixed settings in each arm. All eighteen methods were checked. None of these reduced panels passed an arm at the chosen settings. Distinct VM executions of the same timestamps supply a sensitivity check.

</details>

## Related work

The reflected waiting-time recurrence has classical predecessors in queueing and traffic shaping. The contribution here is its reduction to the union of all circular phase constraints, with a checked correctness model and failed performance predictions. Ordinary endpoint and early impossibility checks often finish first.

[Lindley (1952), single-server waiting times](https://doi.org/10.1017/S0305004100027638) · [ITU-T I.371, traffic control and congestion control](https://www.itu.int/rec/T-REC-I.371/en) · [PhysioNet, MIT-BIH Normal Sinus Rhythm Database](https://physionet.org/content/nsrdb/1.0.0/) · [Google cluster trace](https://github.com/google/cluster-data/blob/master/ClusterData2011_2.md) · [UCI household electricity archive](https://archive.ics.uci.edu/dataset/235/individual+household+electric+power+consumption)
