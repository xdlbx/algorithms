# Rank Raster native benchmark

For a report built from pickup times, the complete result counts all clock origins giving each peak. With 300-second bins, pickups at 299, 300 and 301 seconds give peak two at two origins and peak three at 298 origins. [Worked example and interpretation](../../../README.md#what-problem-does-this-solve)

The safety-checked public C++ entry point met the elapsed-time criterion on the 300-second NYC taxi workload. The 60-, 900- and 3,600-second widths each missed at least one required comparison across three studies. The Java version lost those claims after the histogram controls were strengthened. These measurements concern exact peak-load profiles on compact, sorted integer clocks on an Apple M1 Pro.

Each call starts with a plain array of 32,768 taxi pickup timestamps on one date. It returns the number of integer clock origins attaining each maximum reporting-bin occupancy. Times include constructing the work arrays, returning the entire sparse profile and checking that result. No index is reused between calls. All 64 dated queries exercised the dense rank route. [Clock spans and route checks](real-routes.csv) · [Public input derivation and independent profile checks](../corpus/)

## Results

The final C++ package checks the entire unsigned order before using a timestamp as an array index. The 300-second setting won every paired comparison across all three panels. In the final panel, its four paired median time fractions were **0.837 / 0.836** in worker A and **0.832 / 0.875** in worker B. Each fraction summarizes eight real dates against their fastest applicable independent alternatives. This corresponds to 12.5%–16.8% less median elapsed time on the tested machine. The 60-second setting lost one November group. At 3,600 seconds the guarded code lost individual groups and exceeded the 0.90 threshold in worker B. Although the guarded code passed at 900 seconds, that width had already missed the fixed-loop study. [Safety reattestation](packaged-reattest/results/summary.csv) · [Final source and raw evidence ledger](packaged-reattest/qualification.json)

The table shows the intermediate fixed-loop study, before adding complete input-order validation. Values are median elapsed fractions for that intermediate C++ implementation divided by the fastest independent control on the *same date*. Each pair gives April / November, with eight dates per month. Hardware, source groups, implementation and thresholds were fixed; the second worker is a fresh timed process on the same dates and machine.

| Width in seconds | C++ worker A | C++ worker B | Paired wins in four arms | Decision |
|---:|---:|---:|---:|---|
| 60 | 0.598 / 0.632 | 0.606 / 0.645 | 32/32 | Pass |
| 300 | 0.567 / 0.593 | 0.551 / 0.587 | 32/32 | Pass |
| 900 | 0.605 / 0.632 | 0.597 / 0.718 | 31/32 | Miss |
| 3,600 | 0.727 / 0.729 | 0.720 / 0.736 | 32/32 | Pass |

At 300 seconds the stronger-study worker A candidate medians were 10.18 µs in April and 11.25 µs in November. At 900 seconds the November 2 result in worker B was 54.43 µs against a 24.03 µs fixed eight-stream histogram. That observation remains in the data and prevents admission at that width.

Java initially met the threshold at three widths against the parameterized controls. In the stronger run, explicit four- and eight-stream loops improved Java's independent histograms. At 60 seconds Java's candidate fractions were 0.974 / 1.014 and 0.982 / 1.027; individual wins were 5/8, 3/8, 6/8 and 4/8. At the other three widths it also missed at least one required arm. Java remains available as a correctness-tested research implementation.

[All initial comparators and results](results/summary.csv) · [Final extra-control results](explicit-streams/results/summary.csv) · [Every dated pairing with the winning control](explicit-streams/results/paired.csv) · [Rank-family implementation sensitivities](explicit-streams/results/sensitivities.csv)

## Study design

**Training** used eight earlier February 2019 pickup dates at three widths. A fixed score selected one ordinary public method per language before timing April or November. C++ uses narrow ranks where they fit and an AArch64 NEON skip-and-repair prefix pass. Java uses scalar rank maxima available in Java SE 17. The sealed implementation-benchmark labels and controls are recorded in the machine-readable taxonomy. [Selection rule](TRAINING.md) · [Training scores](training/training-scores.csv) · [Final method identities and source hashes](qualification.json)

**Primary testing** included 35 independent controls below the direct-enumeration cutoff and 34 above it. Counting controls included histograms with banked counters, single histograms fed by 4, 8 or 16 disjoint streams of sorted keys, scalar and SIMD prefix addition, rolling windows, checked run-length groups, cursor fills and a static per-bin table. The full earlier family of pair- and event-based algorithms was also measured. The 12 rank-overwrite variants are separately reported as implementation sensitivities, including an interleaved rank scatter that explicitly repairs repeated keys at stream boundaries. Rank Hit from the previous study remains an independent competitor. The primary panel recorded 12,160 verified timed batches, apart from training and warmup. [Frozen protocol](PLAN.md) · [Raw primary observations](results/)

**Falsification** added ten fixed-loop counting controls, rerunning the complete previous panel. Each stream has its own cursor; dedicated four-, eight- and sixteen-stream functions remove the dynamic inner lane loop. These include narrow and ordinary words, explicit vector prefix addition and explicit vector row differences. The secondary panel recorded 14,720 verified timed batches. A width must pass both studies, both workers and both months. The rule requires all eight distinct date comparisons faster and an exact median fraction at or below 0.90. After these two panels a third full C++ reattestation became necessary for the shipped order guard. Both studies achieve resolved timings for the retained C++ cases. [Extra-control plan](explicit-streams/PLAN.md) · [All secondary observations](explicit-streams/results/) · [Sixteen raw-file digests](raw-sha256.csv)

**Safety reattestation** ran the shipped validated C++ implementation against all fixed-loop competitors again. The source now rejects malformed descending inputs before any direct write, as well as invalid width. A portable adjacent-inversion reduction scored best on the known February slices. AddressSanitizer and UndefinedBehaviorSanitizer checked dense, compact, equal-endpoint and sparse invalid arrays, unsigned boundary cases and the ordinary physical oracle. The final four raw files contain another 7,360 batches on the same dates and fresh workers. [Final raw evidence](packaged-reattest/results/) · [Regression and sanitizer record](packaged-reattest/sanitizer.log)

The two real months are distinct input groups. Repeated timing workers share CPU architecture, operating system, dates and input representation. Source support for other coordinate spans, architectures and widths is broader than the demonstrated timing claim. The mixed results in Java show why native language and control implementation matter.

## Reproduction

Use a POSIX system with Python 3.10+, a C++20 compiler and JDK 25. The Java public library targets Java 17; the benchmark additionally compiles and runs Vector API frequency controls from JDK 25. The measured toolchains were Apple clang 17.0.0 (-O3 -march=native) and Amazon Corretto 25.0.5.1 with a 512 MiB fixed heap. Java uses three separate synthetic prewarming sweeps. A POSIX file lock serializes timed language processes. The benchmark records elapsed ns, calls, source date, width, method order and full profile.

Reconstruct the pinned corpus at ../corpus/fixtures as described in its guide, then run from this directory:

```sh
export JAVA_HOME=/path/to/jdk-25
python3 replay.py /tmp/rank-raster-replay --corpus ../corpus/fixtures --lock /tmp/algorithm-timings.lock
```

The replay builds outside the checkout and verifies the archived source hashes. It reconstructs the synthetic warmup inputs and checks the frozen real-input digests and order. The first two panels compile the historical pre-validation C++ source. The third panel compiles the guarded public C++ header and reruns the full expanded comparator set. Each timed call checks the complete profile. Reproduced summaries are written under `results/`, `explicit-streams/results/` and `packaged-reattest/results/` in the chosen output directory. Add `--verify-only` to run the original correctness registries and current package safety tests without timing. [Final C++ source and input digests](packaged-reattest/qualification.json) The source tree retains original timing data and normalized schedules with fixture filenames. FROZEN.sha256 records the original source and machine-specific generated schedule fingerprints. Absolute path strings in regenerated temporary schedules can differ. Fixed method ordering and input digests remain independent of those paths.

Both language packages carry stand-alone tests. The original native timed registry passed 3,309,152 differential checks per language on 69,149 input/width cases; adding all fixed loops raised this to 4,000,642 checks per language. Small-domain cases are compared with direct physical binning and arbitrary-width cases use an independent event-sweep reference. The separate real corpus was checked by three independent formulations. [C++ package and build](../../../cpp/) · [Java package and build](../../../java/)
