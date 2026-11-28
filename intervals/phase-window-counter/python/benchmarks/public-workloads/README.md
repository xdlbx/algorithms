# Interval capacity on recorded meter and earthquake events

These recorded timestamps model a report with a flexible clock alignment and a fixed limit on events per bin. Each result counts how many uniform grids meet that limit over the sample. [Worked example and interpretation](../../../README.md#what-problem-does-this-solve)

Neither Phase Window Counter nor Anchor Mask Counter passed the external performance rule on these recordings. The five languages, two algorithms and eight source/width/capacity settings give 80 decisions. Every measured method returned the correct answer. Java Anchor, the entry supported by a previously confirmed synthetic warm-JVM workload, missed one discovery month on its most promising recorded workload. [Full decisions](results/summary.csv) · [Per-month comparisons](results/paired.csv) · [Pre-timing protocol](PLAN.md)

## Recorded inputs

For each source, six discovery months and six confirmation months supply disjoint 256-observation windows. Each monthly window contains the first 256 eligible observations, so it can cover substantially less than a calendar month. Widths are integer seconds. Members of each panel share source, measurement conventions and calendar period. These fixtures test fixed chronological samples on one computer.

- **Household meter.** We use minute readings with global active power at least 3 kW in January–June 2007 and January–June 2008. Missing readings are skipped. We retain the recorded France civil-time labels as naive seconds from 1970-01-01, without a daylight-saving offset. Minute, five-minute and quarter-hour windows represent capacities on high-load readings. Width 61 is a sensitivity check for the one-minute cadence. Georges Hébrail and Alice Bérard created the series and UCI distributes it under CC BY 4.0. [Dataset and license](https://doi.org/10.24432/C58K54)
- **Worldwide earthquakes.** We query the USGS ANSS Comprehensive Earthquake Catalog for chronological earthquake origins of magnitude ≥2.5 in January–June and July–December 2019. The API is limited to the first 256 origins per month. We retain whole UTC seconds, rounding partial seconds down, and preserve repeated times. The queries cover 60, 300, 900 and 3,600-second bins. The catalog can receive revisions. The included sample of event seconds and the hash of each original CSV identify the measured snapshot. [USGS catalog API](https://earthquake.usgs.gov/fdsnws/event/1/) · [ComCat documentation](https://earthquake.usgs.gov/data/comcat/)

There are 24 distinct event windows and 96 capacity queries. All phases were valid on 24 queries, no phases were valid on 70, and two yielded intermediate counts. This imbalance limits inference about interior intersections. Every timed run used the same 256 values within its monthly/source window. [Selected observations](sampled-seconds.csv) · [Original source SHA-256s](source-digests.csv) · [Exact counts and input digests](results/validated-inputs.csv)

## Methods and checks

We time the five public implementations of each counter on Python lists, Ruby Arrays, Java long arrays, Rust u64 slices and Go uint64 slices. The other methods include the two anchored scalar and difference-array controls, an endpoint event sweep, a dense difference array, bitsets, direct phase-by-phase occupancy, and three general shortcuts. The combined shortcut checks for both sufficient conditions at each index. The separated control returns the width if all c-neighbor gaps are at least w. The crowded control returns zero if any 2c+1 observations fit within span w. All three use the exact Phase Window routine for unresolved cases.

A logically independent oracle enumerates each phase and counts occupants in each physical bin. A second checker sweeps the individual observations' boundary-crossing events, maintains the count of over-capacity bins and verifies all 5,280 timed final batches. This checks every timed method row across both panels, with 8,146,514 checked calls in total. The labels, hash validation, ordering assumptions and input reading are outside timed batches; each individual result check is inside. Raw measured rows retain total nanoseconds and calls, allowing reconstruction of amortized durations.

Each discovery and confirmation panel is run in a separate process. Java runs two full passes over synthetic calibration inputs within that same JVM before measuring real events. Rep 0 rows are warmups excluded from analysis. The methods are shuffled deterministically at each query. The timer targets 250 microseconds per batch up to 4,096 calls; amortized sub-microsecond observations need ≥16 calls and ≥20 microseconds total to count as resolved. On 58 of 80 decisions all candidate and fastest-rival measurements met this rule. Even if the timing-resolution rule is ignored, zero of 80 decisions passed.

## Reading the result

For each month, divide the candidate's elapsed time per call by that month's fastest eligible rival, including its sibling. Each panel must have median ≤0.90 and win all six months. Both independent calendar panels must meet the rule. A proposed external winner must also reproduce in fresh workers.

| Example | Discovery median candidate/fastest, wins | Confirmation median, wins |
|---|---:|---:|
| Java Anchor, high-load meter, width 61 cap 1 | 0.589, 5/6 | 0.694, 6/6 |
| Rust Anchor, same query | 0.743, 6/6 | 0.900, 5/6 |
| Go Phase, high-load meter, width 60 cap 1 | 0.777, 5/6 | 0.760, 6/6 |

The initial nine-method pilot selected Go Phase on the width-60 meter query. Every phase works on this input because observations are always separated by at least a minute. Adding the separate early-exit controls and rerunning all implementations removed that provisional pass. The pilot and the final follow-up are explicitly retained. No final entry advanced to fresh-worker confirmation. [Pilot decisions](pilot/results/summary.csv) · [Final decisions](results/summary.csv)

## Reproduce

From the repository root, use Python 3.9+, Ruby with the CSV standard gem, a JDK 17+, stable Rust with Cargo and Go 1.22+. Expose the desired tools on PATH, or set PYTHON, RUBY, JAVA, JAVAC, CARGO and GO. The measured run used macOS 15.7.7, Apple M1 Pro, Python 3.12.13, CRuby 4.0.6 with YJIT off, Amazon Corretto 25.0.5.1, Rust 1.95.0 with native CPU tuning, and Go 1.27.4.

```sh
study=intervals/phase-window-counter/python/benchmarks/public-workloads
build=$(mktemp -d)
export PYTHONDONTWRITEBYTECODE=1
python3 "$study/fixtures.py" "$build/fixtures"
python3 "$study/run.py" "$build/fixtures" "$build/runners" "$build/results"
python3 "$study/summarize.py" "$build/results"
python3 "$study/verify.py" "$build/results"
```

The default fixture rebuild works offline from the sampled seconds. To retrieve all 13 originals and verify their digests, add `--upstream "$build/downloads"` to the fixtures command. An existing UCI archive may be supplied with `--meter-zip FILE`. The runner copies the existing study drivers and public implementations into the scratch tree, adds the benchmark-only controls there, and acquires the repository host timing lock for each language/panel. Cargo may need the pinned SHA-2 dependency on first use. Add `--pilot` to the fixtures, summarize and verify commands to replay the nine-method design. Each stage/language raw file lives under [results](results/).

## Later-month Java diagnostic

Two additional freshly warmed JVMs each tested all eleven methods on twelve previously unused 2009–2010 UCI meter samples for Java Anchor at width 61 and cap 1. It won five of six months in 2009 and all six in 2010 in both processes. January 2009 was the shared exception. The original discovery failure remains part of the decision. [Full diagnostic, medians and reproduction](near-wins/results/)
