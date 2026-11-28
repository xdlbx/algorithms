# Anchor Mask Counter benchmarks

Think of a one-second batch with a limit on admitted events. The returned integer counts the clock offsets that satisfy the limit for the entire trace. [Worked example and interpretation](../../README.md#what-problem-does-this-solve)

Four language implementations count valid phases of the same integer grid on pre-sorted input. Each measured fixture supplies the same coordinates, width and capacity to the candidate and every eligible comparison method. The primary suite contains 28 workload cells and 112 language/cell combinations. A held-out suite isolates a short witness with 32 surviving positions. [Primary comparisons](comparison.csv) · [Every primary baseline](summary.csv) · [Head-to-head with Phase Window Counter](versus-phase-window.csv) · [Interior-hole experiment](interior-holes/README.md) · [Exploratory discovery pilot](discovery-pilot/README.md)

## Measured outcomes

Against the fastest eligible control, the candidate had a paired median above 1 in seven of 77 unflagged comparisons. The largest margin was 2.9%. All seven ranges included 1. No unflagged primary cell favored the candidate on all five paired trials. The strongest controls usually outperformed the mask even where the mask improved substantially on the previous general algorithm.

| Language | Unflagged fastest-control comparisons | Candidate ahead by paired median | Candidate ahead of Phase Window by paired median, among its unflagged comparisons |
|---|---:|---:|---:|
| Python | 21 | 1 | 20/21 |
| Ruby | 24 | 4 | 18/24 |
| Java | 17 | 2 | 15/18 |
| Rust | 15 | 0 | 15/18 |

On the million-key early wrapping witness, the paired median over Phase Window ranged from 2.90× in Python to 82.49× in Java. Projected difference was faster in all four languages. On the million-key late witness, dense difference was faster in all four. On the million-key early contradiction, the final CPython median was 0.865 µs, compared with 75.235 ms for the exploratory scout. The final submicrosecond time is flagged.

Every expected count for all 168 primary fixtures also matched a separate algorithm that tracks actual bin occupancies while individual keys cross grid boundaries. This check uses an independent characterization of overload and runs outside timing. [Independent occupancy verification](occupancy-verification.csv)

## Primary workloads

Every family runs at 1,024 and 8,192 keys. A star marks the four that also run at 1,048,576. Six fixtures per cell provide one warm-up and five measured repetitions. Check the digest, actual first-short-window index, short-window length and expected count in the fixture manifest. [Fixture manifest](fixture-manifest.csv)

<details>
<summary>Parameters and geometry of all 12 workload families</summary>

| Family | Width | Capacity | Constraint geometry |
|---|---:|---:|---|
| early_ordinary | 65,521 | 1 | First gap admits 24 consecutive nonwrapping phases, all survive. |
| early_wrap ★ | 4,294,967,311 | 1 | First gap admits eight phases across zero, all survive subsequent broad windows. |
| late_wrap ★ | 65,521 | 2 | Last complete triple provides the first eight-position witness. An earlier constraint leaves six survivors. |
| singleton_anchor | 65,521 | 1 | The first short gap admits exactly one surviving phase. |
| broad_shared | 65,521 | 1 | Many large nonwrapping windows share a broad intersection. |
| no_short_empty ★ | 4,093 | 1 | Two disjoint nonwrapping 100-position windows decide emptiness before a long unconstrained tail. |
| distributed_exclusions | 4,294,967,311 | 2 | Wrapping windows exclude long intervals distributed around the grid. No short witness. |
| tiny_width | 32 | 2 | Multiple wrapping constraints on the entire one-word domain leave eight phases. |
| duplicate_cluster | 257 | 2 | The first three coordinates coincide. |
| n_le_c | 65,521 | n | Capacity alone permits every phase. |
| trace_clock_clear ★ | 120 | 2 | Minute-spaced timestamps have two-step gap exactly equal to width. All 120 phases survive. |
| trace_clock_overbooked | 61 | 1 | One-minute source cadence against a 61-second grid ultimately rules out every phase. |

</details>

The synthetic fixtures construct independent pairs or triples five grid widths apart. Several cross the signed 64-bit boundary. The capacity-only fixture is identical across repetitions. Some early-contradiction replicates share a byte sequence because their random displacement has few possible values. The UCI cases use overlapping, deterministically sampled windows of the same regular clock. The observations measure run-to-run performance on those workload designs. [Generator and independent reference](generate.py)

## Methods and measurement

- **anchor-mask** is the candidate implementation for each language. Its discovery scan intersects broad ordinary windows as it searches for the first short witness. If none appears, it uses the saved interval bounds to finish the general case.
- **phase-window** uses the four kernels from the original Phase Window Counter revision. The experiment verified those source files against the historical tagged versions. [Pinned source](https://github.com/xdlbx/algorithms/tree/5a4fd70cc1ffc83dc4aa4eb0a688a310f4b1125f/intervals/phase-window-counter)
- **anchor-scalar** enumerates at most 64 possible phases after the same discovery procedure, stopping at the first failed constraint for each phase. **anchor-difference** uses that same discovery, maintains a live interval, trims addressable edges and records internal exclusions in a small difference array. Its final prefix sum counts survivors.
- **endpoint-sweep** sorts and sweeps boundary events for the forbidden arcs. **dense-difference** uses a grid-sized array when width ≤65,536. **bitset** uses a full-domain bitset when the same width limit holds and width × max(1, n−capacity) ≤2³¹. **direct** checks the occupancy of each bin at every phase when n × width ≤2,000,000. Language-specific implementations retain the short-circuits used in the Phase Window study.

Each table row gives the elapsed nanoseconds for a batch. Divide by `calls` before comparing methods. The driver verifies each return against the independent sorted union of forbidden intervals. Width, capacity, result, method position and fixture metadata are checked again by the summary script. Preparation, checksums, conversion to the native array and reporting take place outside timed intervals. Both dynamic languages use their native lists of integers. Java uses a primitive long array and unsigned comparisons. Rust uses a u64 slice and black-boxes dispatch and input. [Schedule](schedule.csv) · [Summary checks](summarize.py)

A seeded permutation sets the method order in each workload cell. A cyclic shift rotates that order over repetitions. Each repetition permutes workload cells independently. Repetition zero, executed before all measured blocks, supplies one warm-up per method and cell. The warm-up estimates a batch size that targets 500 µs. Measured batches below 250 µs grow toward 500 µs up to 4,096 calls. All calls and timed chunks contribute to the recorded totals. Runtime checks and loop overhead remain in those totals. The raw panel contains 4,584 rows, including 3,820 measured rows. A host-wide file lock serialized the timed processes. Shared-machine scheduling, JIT behavior, garbage collection, cache state and thermal changes can still affect measurements.

For each comparator the paired ratio is its time per call divided by the candidate's time per call on the same repetition. Summaries give per-method medians and the median and range of the five paired ratios. The fastest comparator per cell is selected by its median time. A comparison is flagged when either median is below 1,000 ns/call or any measured batch for either method lasts less than 50,000 ns. Treat flagged cases as correctness and scale observations. Five repetitions on one system do not establish statistical significance.

## Reproduction

Tests used macOS 15.7.7 (24G720), Apple M1 Pro, 10 CPU cores and 16 GiB of RAM. The four runtimes were CPython 3.12.13, CRuby 4.0.6 with YJIT disabled, Amazon Corretto 25.0.5.1 with `-Xms1g -Xmx1g`, and rustc 1.95.0 (LLVM 22.1.2) in release mode with `-C target-cpu=native`. There was one process per language and panel. Java used its normal tiered JIT. Timings measure native-language kernels on warm, read-only in-memory coordinates.

Download Georges Hebrail and Alice Berard’s *Individual Household Electric Power Consumption* archive. The generator verifies its SHA-256, reads only the first 1,114,112 civil timestamps, maps them to seconds since the civil epoch and checks that every timestamp is 60 seconds after its predecessor. The study uses timestamp columns only. The original dataset is licensed CC BY 4.0. [UCI dataset and download](https://doi.org/10.24432/C58K54)

From this directory, run the following command with approximately 250 MiB of free space for primary fixtures and additional space for compiler outputs. Python 3.10+ supports the bitset comparator, and Ruby requires the standard CSV library. The reproduction script accepts `PYTHON`, `RUBY`, `JAVA`, `JAVAC` and `CARGO` environment overrides for tool locations. It verifies the regenerated files' manifests, builds the harnesses, times each language under the common lock and writes outputs into the replay directory.

```sh
./replay.sh /path/to/uci-archive.zip /path/to/primary-replay
```

To validate the retained raw files and regenerate the summaries, run `python3 summarize.py`. [Python raw](timings.csv) · [Ruby raw](../../ruby/benchmarks/timings.csv) · [Java raw](../../java/benchmarks/timings.csv) · [Rust raw](../../rust/benchmarks/timings.csv)
