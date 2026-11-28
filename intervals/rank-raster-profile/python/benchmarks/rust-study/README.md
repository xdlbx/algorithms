# Rust performance on public New York taxi pickups

For pickups at seconds 59, 60 and 61, shifting nonoverlapping 60-second bins produces a peak of two at two origins and three at the other 58. The measured Rust code computes the same distribution on recorded pickup samples. [Worked example and interpretation](../../../README.md#what-problem-does-this-solve)

On 16 April and November 2019 dates, the frozen rank-overwrite implementation and its independently packaged replay both beat the fastest eligible independent method on **every measured 60-second worker/date**. In the frozen result the four worker/month medians of paired candidate-to-fastest time were 0.690–0.702. The packaged replay's largest such median was 0.697. Each subject returned the complete sparse distribution of peak bin occupancy across all integer phases. A 0.70 ratio indicates 30% lower elapsed time.

| Width, seconds | Frozen wins / 32 | Packaged wins / 32 | Largest median ratio, frozen | Largest median ratio, packaged |
|---:|---:|---:|---:|---:|
| 60 | 32 | 32 | 0.702 | 0.697 |
| 300 | 32 | 31 | 0.701 | 0.735 |
| 900 | 31 | 32 | 0.737 | 0.731 |
| 3,600 | 31 | 29 | 0.795 | 0.803 |

Only 60 seconds satisfied the prespecified margin and all-date requirement in both builds. At 900 seconds the frozen 14 November worker B candidate took 33.95 µs against an eight-stream conventional frequency table's 24.16 µs. At 3,600 seconds the frozen 11 April worker A candidate took 53.23 µs against the packed eight-stream table's 26.58 µs. On all four widths a near-identical rank-overwrite variant sometimes won and the chosen kernel never passed the unrestricted 10% comparison. The archived dates, sorted in-memory representation, compiler and hardware define the scope.

The corpus contributes eight dates per month, each with the first 32,768 taxi pickups starting at 07:00. The two fresh workers repeat these dates, so each width covers 16 distinct inputs. Each scheduled method supplied one correctness warmup and at least five timed calls covering at least five milliseconds per observation. The original panel has 4,384 observations and 719,872 verified calls. The packaged repeated panel has 4,384 observations and 704,836 verified calls. Input verification and result comparison were outside the timer. Allocation and output construction were timed. Elapsed warm-cache times include ordinary shared-host variability. Eligibility uses medians of per-date ratios and the fastest eligible method separately on each date.

The primary reference is the SIMD u16 rank scatter with a shortcut for complete blocks and width-specialized reduction. Independent controls include single and interleaved conventional frequency arrays, replicated frequency banks, packed cumulative sums, chronological sliding occupancy, sorted two-cursor ranks, folded envelopes, point sweeps, static bin tables, marked pairs and eligible direct phase enumeration. Twelve sibling constructions change rank overwrite, carry or row reduction. All 35 method IDs, their roles and the direct-enumeration budget are recorded in the [method registry](methods.json). [Scope](scope.json) · [combined results](release-rollup.csv) · [raw frozen panel](results) · [raw standalone replay](packaged-reattest) · [plan](study/PLAN.md) · [machine and compiler](environment.txt).

## Reproduce

The commands below run from the repository root with Rust 1.95 and Python 3. Regenerate the public corpus if needed using the adjacent [corpus guide](../corpus/README.md). The corpus includes the two source checks, fixture digests and reference responses. The full source file in frozen-source is intentionally preserved so the original pre-packaging experiment can be reproduced byte for byte.

```sh
alg=intervals/rank-raster-profile
study="$alg/python/benchmarks/rust-study"
corpus="$alg/python/benchmarks/corpus/fixtures"
peak=intervals/peak-pair-profile/rust
python3 "$study/study/check_freeze.py"
python3 "$study/study/audit.py" "$corpus" "$study/results" "$study/methods.json"
python3 "$study/study/audit.py" "$corpus" "$study/packaged-reattest" "$study/methods.json"
mkdir -p /tmp/rank-raster-study
python3 "$study/study/run.py" "$study/frozen-source/rust" "$peak" "$corpus" . /tmp/rank-raster-study/original --lock /tmp/rank-raster-study/measure.lock
python3 "$study/study/run.py" "$alg/rust" "$peak" "$corpus" . /tmp/rank-raster-study/packaged --lock /tmp/rank-raster-study/measure.lock
python3 "$study/study/summarize.py" /tmp/rank-raster-study/original
python3 "$study/study/summarize.py" /tmp/rank-raster-study/packaged
```

The public crate includes the sparse marked-pair fallback as its own module and requires no Cargo dependencies. The original study linked that same fallback from the sibling crate. After embedding it, the public API was retimed under the complete original protocol. The dense source differed only by two lines declaring the local module. A Rust compiler assembly comparison matched 28 of 29 non-fallback function bodies after normalizing local labels and relocated constants. Register allocation changed in the route dispatcher. The external crate consumer and boundary tests were also rerun using a newly extracted archive with an empty build directory.
Run `python3 study/package_consumer.py` from this study directory with Python 3.12+ and Rust on PATH to reproduce the external package tests without a registry.
