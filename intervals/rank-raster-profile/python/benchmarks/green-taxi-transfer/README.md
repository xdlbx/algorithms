# Green-taxi workload transfer on Apple M1 Pro

The question is the same on green and yellow trips. For a completed sample of pickup seconds, how often does each busiest-bin count occur as every boundary shifts? Sampling 4,096 green pickups per date tests the cost on a lower-density timeline. [Worked example and interpretation](../../../README.md#what-problem-does-this-solve)

The checked C++ 300-second function lost every one of 32 worker/date races on this lower-density corpus. The Rust 60-second function won all 32 against its independent rivals and won all 32 again after six more tuned histogram implementations were added. The methods process different widths in different languages, so these times do not compare C++ with Rust directly.

| Port and width | Independent rivals | Wins | March A / B median ratio | September A / B median ratio |
|---|---:|---:|---:|---:|
| C++, 300 s | 45 | 0/32 | 1.491 / 1.489 | 1.511 / 1.549 |
| Rust, 60 s | 22 | 32/32 | 0.772 / 0.775 | 0.762 / 0.761 |
| Rust, 60 s, additional literal cursor controls | 28 | 32/32 | 0.805 / 0.822 | 0.822 / 0.836 |

Each value is the median of candidate time divided by the fastest eligible independent time on each of eight dates. Below one favors the candidate. The early search and yellow-taxi admission did not use these green-taxi dates. This is a workload-transfer experiment; the existing release scope remains limited to its separately published dates, host and widths. The six-control followup was designed after the first green panel completed and used the same dates.

## Absolute times by date

Times below are microseconds per full profile, as the median of the two worker-specific batch means. The Rust columns use the stronger 41-method followup. For exact per-worker times and the winning method on every date, see the [original comparisons](results/paired.csv) and [Rust followup comparisons](explicit-rust/results/paired.csv).

<details>
<summary>Absolute timings for all 16 dates</summary>

| Green-taxi date | C++ 300 s | Best independent C++ | Rust 60 s | Best independent Rust |
|---|---:|---:|---:|---:|
| 2018-03-02 | 9.902 | 6.662 | 4.241 | 5.226 |
| 2018-03-05 | 9.210 | 6.359 | 4.079 | 5.009 |
| 2018-03-08 | 10.342 | 6.952 | 4.464 | 5.584 |
| 2018-03-11 | 16.031 | 10.272 | 6.577 | 8.217 |
| 2018-03-14 | 9.927 | 6.727 | 4.319 | 5.282 |
| 2018-03-17 | 13.884 | 9.077 | 5.624 | 7.006 |
| 2018-03-20 | 9.794 | 6.578 | 4.241 | 5.189 |
| 2018-03-23 | 9.926 | 6.710 | 4.304 | 5.337 |
| 2018-09-02 | 17.621 | 11.198 | 7.072 | 8.752 |
| 2018-09-05 | 10.511 | 6.923 | 4.496 | 5.478 |
| 2018-09-08 | 15.285 | 9.778 | 6.410 | 7.896 |
| 2018-09-11 | 12.098 | 7.935 | 5.045 | 6.194 |
| 2018-09-14 | 10.817 | 7.244 | 4.745 | 5.658 |
| 2018-09-17 | 10.579 | 7.077 | 4.599 | 5.645 |
| 2018-09-20 | 10.744 | 7.171 | 4.571 | 5.451 |
| 2018-09-23 | 17.259 | 10.722 | 6.995 | 8.279 |

</details>

## Data and checks

Attempted March and September 2018 dates 02, 05, 08, 11, 14, 17, 20 and 23. Every date supplied at least 15,734 green pickups from 07:00 through midnight. Retain the first 4,096 in civil-second order with repeats. Across the 16 dates, coordinate spans ranged from 9,755 to 21,174 seconds. Median event density was 0.360 pickups per possible second and median occupied-site fraction was 0.295. For comparison, the original 16 yellow-taxi dates with 32,768 events had median density 3.246 pickups per possible second. The service, year, sample size and density all change together, so this design cannot assign the timing difference to density alone.

Two Parquet files were obtained directly from the NYC Taxi and Limousine Commission's data distribution, March and September 2018. Each raw hash and first-party URL is recorded. Small binary fixtures alone are archived here, with file-level digests. Each full reference histogram was first built by physically assigning every one of 4,096 events to its bin for each phase. The 16 dates and two widths required 5,760 separate phase maxima. Cross-checking all 32 complete histograms against the existing event-sweep, interval-union and boundary-counting oracle gave identical results. [NYC TLC data and provenance](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [source digests](fixtures/sources.csv) · [availability and attempted dates](fixtures/availability.csv) · [density](fixtures/density.csv) · [phase answers](fixtures/phase-peaks.csv) · [independent checks](fixtures/cross-checks.csv)

## Fairness and limits

The entire shipping C++ public header, including its required unsigned-order validation, and the standalone Rust crate entry point were called unchanged. C++ controls generally assume the caller already supplies a sorted sequence. That work therefore contributes to the C++ end-to-end comparison. Among C++ rivals, conventional four-, eight- and sixteen-stream histogram implementations supplied the strongest times. Among Rust primary controls, width-specialized 4/8-stream packed counters led; after adding six manually unrolled variants, the 8/16-stream NEON controls often led. Input reading, decoding and fixture generation are outside timing. Both original language harnesses include allocation, all processing and conversion to the returned sparse result. The C++ control adapter checks and destroys the complete returned result inside each timed call; the Rust harness validates the result after stopping the timer.

Two fresh processes per month in each port repeat the same eight physical dates in separately seeded order. A batch has one untimed correctness warmup, at least five timed calls and five milliseconds total. Elapsed batch means are timing units, and medians summarize dates and workers. The machines, forks or repeated calls do not count as additional source groups. Primary evidence includes 1,856 C++ observations and 735,571 verified calls, plus 1,120 Rust observations and 518,306 calls. The Rust followup adds 1,312 observations and 651,989 verified timed calls. The Rust primary won 20/32 when its rank-family siblings were also eligible; it won 12/32 in the supplemental sibling-inclusive comparison. Neither sibling panel met the 10% threshold. Other CPU architectures, widths, languages, multi-threaded designs, disk-to-result timing, and untested libraries are outside this transfer panel.

[Preregistered design](study/PLAN.md) · [source and compiler digests](results/source-digests.csv) · [complete raw results](results/) · [additional Rust challenge](explicit-rust/) · [all method classifications](results/roles.json)

## Reproduce

Run from the repository root on AArch64 with C++20, Rust 1.95 and Python 3. To use the exact frozen small inputs without a network download:

```sh
study=intervals/rank-raster-profile/python/benchmarks/green-taxi-transfer
out=/tmp/green-transfer
mkdir -p "$out/fixtures"
cp "$study"/fixtures/*.csv "$out/fixtures/"
tar -xzf "$study/fixtures/keys.tar.gz" -C "$out/fixtures"
python3 "$study/study/check_oracle.py" "$study/../corpus/oracle.cpp" "$out/fixtures" "$out/independent.csv"
python3 "$study/study/run.py" . "$out/fixtures" "$out/results" "$out/build" "$out/timing.lock"
python3 "$study/study/summarize.py" "$out/fixtures" "$out/results"
```

To independently rebuild the fixtures, run `python3 "$study/study/prepare.py" "$out/parquet-cache" "$out/regenerated"` with PyArrow 19.0.1 and NumPy; compare its sources.csv, manifest.csv, phase-peaks.csv and answers.csv with those here. The producer preserves unavailable dates instead of backfilling. RUSTC and CXX can be set to explicit compiler paths. The [supplemental Rust guide](explicit-rust/README.md) gives its complete replay command.
