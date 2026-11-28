# Mean-Width Pair Sort on Swift and JavaScript

[Algorithm guide](../../../README.md) · [Research paper](../../../Mean-Width-Pair-Sort.pdf) · [Swift source and local package](../../../swift/README.md) · [JavaScript source and local package](../../../javascript/README.md)

## Finding

Both ports correctly sorted full-width unsigned keys. Neither passed the release test on fresh samples of real timestamps. At 65,536 keys, the fastest Swift comparator took 49.3% as long as Mean-Width. The JavaScript candidate had a favorable 1.079× median ratio and lost one of the nine paired comparisons. Both packages remain research source.

![Per-input fastest comparator over Mean-Width Pair Sort on shuffled UCI timestamps, measured on Swift and JavaScript during the screen and independent holdout.](qualification.png)

Percentages and ratios measure elapsed time on one Apple M1 Pro with Apple Swift 6.1.2 using `-O -whole-module-optimization` and Node.js 24.22.3 with V8 13.6.233.17. Each plot point is the median of per-input fastest-control time divided by candidate time. Parentheses count the repeats in which the candidate beat every control. [Plot data](qualification-data.csv)

## Screening on the original corpus

The screen replicated the 44 family/size combinations in the [main fixture generator](../../../../exact-slot-sort/python/benchmarks/fixtures/generate.py). Each used a warm-up and five measured permutations. Every run was checked against an independently sorted copy. Across all cells, Swift won 19 of 44 paired medians against the control with the lowest marginal median. Eight cells exceeded 1.10× on all five comparisons against that control. A direct BigInt JavaScript implementation won 0/44. A second, fresh JavaScript panel included the direct implementation as an additional comparator. The unsigned-lane implementation won 13/44; seven cells exceeded 1.10× on every paired comparison against the marginally fastest comparator. These screen statistics use one comparator per cell. The chart and the release decision instead use the fastest control separately on each input.

The screen controls were the unsigned language-native sort, a stable byte radix that skips constant bytes, and direct counting with a four-counters-per-input bound followed by native sort outside that bound. JavaScript radix used native-endian unsigned 32-bit lanes. Candidate and comparator allocations, extrema, grid fitting, scatter, fallback and reconstruction were timed. Loading, making an independent mutable copy and checking the complete result occurred outside the timed region. Timing order was deterministic and randomized within fixture, with one process at a time under the host timing lock. The screen corpus and structure-guided optimization were exploratory. [Original Swift timings](swift-timings.csv) · [Original JavaScript timings](javascript-timings.csv) · [Original summaries](summary.csv) · [Refined JavaScript timings](javascript-lane-timings.csv) · [Refined JavaScript summary](lane-summary.csv)

## Independent confirmation

Before these timings we fixed the target, controls, fixture selection and nine-repeat criterion. Confirmation uses 20 disjoint windows of the original UCI dataset, including warm-ups, instead of reshuffling the old prefix. The first window starts at data row 100,000. Each size has a warm-up window and nine measured windows. Timestamps are civil seconds since 1970-01-01; observed voltages are centivolts. The input is independently shuffled. Additional cells cover aligned jitter, translated jitter, non-power-of-two spacing with jitter, uniform full-width keys and voltage. [Frozen study plan](confirmation-plan.md) · [Fixture generator](heldout.py) · [UCI source, authors and license](../../../../exact-slot-sort/python/benchmarks/fixtures/source/README.md)

Alongside the screen controls, each language implements four same-contract grid rivals: Exact Slot, One Spill, Twin Bucket and Any Spacing. A fitted-width histogram counts elements per bucket, prefix-scatters them, and sorts each bucket. A verified progression control infers the candidate stride from the endpoints, checks every element for divisibility and unique occupancy, and falls back to native sort when the regularity test fails. It accepts arbitrary unsigned keys and receives no timestamp metadata. The JavaScript sibling controls use the same unsigned lane representation where applicable. The held-out JavaScript panel also retains the direct BigInt Mean-Width comparator.

| Language | Real timestamps | Faster repeats | Median fastest-control / candidate | Range |
|---|---:|---:|---:|---:|
| Swift | 4,096 | 0/9 | 0.566× | 0.418–0.581× |
| Swift | 65,536 | 0/9 | 0.493× | 0.416–0.550× |
| JavaScript | 4,096 | 7/9 | 1.083× | 0.713–1.176× |
| JavaScript | 65,536 | 8/9 | 1.079× | 0.861–1.271× |

The predeclared pilot required a median ratio of at least 1.05, successful placement and a win on every held-out repeat. The catalog release threshold is at least 10% less median elapsed time (candidate/control ≤0.90, or control/candidate ≥10/9) in both discovery and independent confirmation. Both ports miss both rules. Verified progression won every real timestamp comparison against Swift; the two grid pair sorts and verified progression provided JavaScript's strongest individual controls. No synthetic cell passed the prospective pilot rule. [All held-out cells](heldout-summary.csv) · [Per-input fastest control](heldout-seeds.csv) · [Swift raw](heldout-swift.csv) · [JavaScript raw](heldout-javascript.csv)

## Unsigned JavaScript arithmetic

The direct port uses BigInt subtraction and division at every placement. The lane port compares and emits unsigned 32-bit halves. For a span below 2⁵² it expresses `x − min` as an exactly represented integer, then floors its binary64 quotient by the fitted width. For a nonintegral quotient the distance to either integer endpoint is at least 1/width, and nearest rounding has absolute error at most `(x−min) / (width × 2⁵²)`, strictly below 1/width. An integral quotient in this range is exact. Wider spans use unsigned BigInt division. Keys retain the full uint64 input range in both implementations.

## Separate correctness corpus

Each language checked every one of 9,331 arrays of length 0 through 5 over six boundary values. JavaScript also checked route parity at 1,764 size, origin and span combinations around 2³² and 2⁵², and up to the unsigned maximum. Eight further arrays each contain 1,048,576 words: sorted, reverse, all duplicates, many duplicates, full-width random, shuffled unique, values clustered near UINT64_MAX, and values crossing the signed boundary. Python generated and sorted exact reference arrays. Swift and both JavaScript implementations compared every output word, including both success and collision-fallback routes. The eight arrays contain 8,388,608 input words per implementation. These checks have no timing role. [Million-key manifest](million-fixture-manifest.csv) · [Swift checks](swift-million-checks.csv) · [JavaScript checks](javascript-million-checks.csv)

## Test coverage

SwiftPM coverage with LLVM reported 39/39 instrumented production lines, 20/20 regions and 1/1 function. The Swift 6.1.2 instrumented file emitted zero branch counters, so no branch percentage is available. V8 reported 122/122 lines, 61/62 branch sites (98.39%) and 2/2 functions across the JavaScript package entry and both implementations. The alternate-endian lane selection had zero hits on the little-endian M1 Pro. The coverage runs exclude tests and benchmark controls. Run `./port_coverage.sh` here to regenerate the source-scoped counts in an isolated output directory. [Coverage table](port-coverage.csv)

## Reproduction

Use Swift 6.1.2, Node.js 24.22.3 and Python 3.9 or newer. Run from this directory. Set `WORK_DIR` to keep outputs in a chosen scratch directory. `screen` regenerates the shared fixture files in the generator's standard ignored location. For confirmation, supply the original UCI ZIP with the SHA-256 checked by the generator.

```sh
./replay.sh small
./replay.sh screen
UCI_ARCHIVE=/path/to/household.zip ./replay.sh heldout
./replay.sh million
```

Schedules and fixture hashes are verified on replay. Hardware and operating-system scheduling affect measured values. The current replay performs expanded pre-timing correctness checks before each panel. To regenerate the checked-in summaries and chart from the retained raw files, run the following from this directory. The chart writer used Matplotlib 3.9.4.

```sh
python3 summarize.py
python3 summarize.py --lanes
python3 confirm.py
python3 qualification_chart.py
```
