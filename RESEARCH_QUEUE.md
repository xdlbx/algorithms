# Algorithm research queue

This queue selects the next experiment for the six-hour research run. Start with the problem someone needs to solve, then open its test plan to see the proposed inputs, output and strongest competitor. The examples illustrate how a result could be used. Each proposed speed improvement still needs measurement. A costly operation in a specialist workload can outrank a small improvement in a widely used API. [Ranking policy and executable](prioritization/research-queue/) · [Candidate records](prioritization/research-queue/candidates.json)

<!-- ranked-queue:start -->

No candidate is active.

1. **[Read sparse line ranges from compressed operational logs](#indexed-log-windows).** An on-call engineer following an error report needs the original log lines around a known line number. An archive viewer could fetch that excerpt without decompressing the whole file.
2. **[Match wind observations to the preceding station record](#asof-clock-repair).** A weather analyst needs the latest station conditions available when each wind sample was taken. The matching row supplies those conditions and a missing match flags a gap in the report.
3. **[Select exact pageview quantiles with a bounded histogram](#capped-exact-quantiles).** An audience analyst wants the median and the high-traffic cutoffs for pages observed in one hour. Four exact view counts can summarize that distribution without producing a ranked list of every page.
4. **[Count an event type directly in a raw JSON-lines buffer](#guarded-json-field).** A maintainer building an activity dashboard wants an hourly count of pull-request events. Reading each record's event type lets the dashboard tally those events even when its payload mentions other types.
5. **[Sum covered positions in sorted annotation intervals](#exon-union-length).** An annotation curator comparing releases wants the total length marked as exon on a chromosome. Counting each reference position once prevents overlapping transcript records from inflating the total.
6. **[Decide whether two posting lists share at least k IDs](#threshold-postings).** A catalog might offer a narrower filter only when at least eight products would remain. It needs a yes or no from the two sorted product-ID lists and can stop as soon as the answer is certain.

<details>
<summary>Priority scores and primary sources</summary>

| Ready rank | Candidate and sources | Category | Reach | Depth | Impact | Likelihood | Effort | Score |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Read sparse line ranges from compressed operational logs (`indexed-log-windows`) · [1](https://github.com/logpai/loghub), [2](https://github.com/facebook/zstd/tree/dev/contrib/seekable_format), [3](https://www.htslib.org/doc/bgzip.html) | compression | 2 | 5 | 5 | 2 | 4 | 10 |
| 2 | Match wind observations to the preceding station record (`asof-clock-repair`) · [1](https://www.ndbc.noaa.gov/historical_data.shtml), [2](https://www.ndbc.noaa.gov/data/historical/cwind/buzm3c2023.txt.gz), [3](https://www.ndbc.noaa.gov/data/historical/stdmet/buzm3h2023.txt.gz), [4](https://www.ndbc.noaa.gov/data/historical/cwind/desw1c2024.txt.gz), [5](https://www.ndbc.noaa.gov/data/historical/stdmet/desw1h2024.txt.gz), [6](https://pandas.pydata.org/docs/reference/api/pandas.merge_asof.html), [7](https://docs.pola.rs/api/python/stable/reference/dataframe/api/polars.DataFrame.join_asof.html), [8](https://numpy.org/doc/stable/reference/generated/numpy.searchsorted.html) | searching | 4 | 3 | 4 | 2 | 2 | 8 |
| 3 | Select exact pageview quantiles with a bounded histogram (`capped-exact-quantiles`) · [1](https://dumps.wikimedia.org/other/pageviews/readme.html), [2](https://dumps.wikimedia.org/other/pageviews/2025/2025-01/), [3](https://dumps.wikimedia.org/other/pageviews/2025/2025-07/), [4](https://numpy.org/doc/stable/reference/generated/numpy.partition.html), [5](https://numpy.org/doc/stable/reference/generated/numpy.bincount.html) | selection | 3 | 4 | 4 | 2 | 2 | 8 |
| 4 | Count an event type directly in a raw JSON-lines buffer (`guarded-json-field`) · [1](https://www.gharchive.org/), [2](https://data.gharchive.org/2025-02-03-0.json.gz), [3](https://data.gharchive.org/2025-08-04-0.json.gz), [4](https://github.com/simdjson/simdjson/blob/master/doc/iterate_many.md), [5](https://github.com/stanford-futuredata/sparser), [6](https://www.microsoft.com/en-us/research/publication/mison-fast-json-parser-data-analytics/) | parsing | 4 | 4 | 4 | 2 | 2 | 8 |
| 5 | Sum covered positions in sorted annotation intervals (`exon-union-length`) · [1](https://www.gencodegenes.org/human/release_47.html), [2](https://www.gencodegenes.org/mouse/release_M36.html), [3](https://bedtools.readthedocs.io/en/latest/content/tools/merge.html) | intervals | 2 | 4 | 4 | 2 | 3 | 8 |
| 6 | Decide whether two posting lists share at least k IDs (`threshold-postings`) · [1](https://github.com/RoaringBitmap/real-roaring-datasets/tree/929d8088817840f43ffaa8592b49373b5a2d43b2), [2](https://github.com/xdlbx/algorithms/blob/7fc156bf287f2bb5a3e464c5a87c5e0e3ef17cd0/sets/bracket-count/python/benchmarks/discovery/results/fixtures.csv), [3](https://pyroaringbitmap.readthedocs.io/en/latest/) | sets | 3 | 3 | 3 | 2 | 2 | 6 |

</details>

The ledger contains 0 blocked and 2 closed.

<details>
<summary>Applications for closed or blocked studies</summary>

- **[Count matches in two packed posting lists](#bracket-count)** (closed). A catalog search needs the number beside a filter. Counting the product IDs shared by two filters tells shoppers how many items satisfy both.
- **[Compute complete road-network distances with tiled frontiers](#road-frontier-tiles)** (closed). A map editor checking a road extract wants to find nearby junctions and spot disconnected ones. The minimum number of road segments from one junction to each other junction gives that neighborhood.

</details>

<!-- ranked-queue:end -->

## How to read the scores

Each score is an ordinal judgment from 1 to 5. **Reach** ranges from a single workflow (1), through a recurring operation in one ecosystem (3), to common use across several ecosystems (5). **Depth** ranges from a small convenience (1), through a material recurring cost (3), to a bottleneck where a specialist repeatedly pays substantial CPU, memory or I/O costs (5). **Likelihood** ranges from an idea with little evidence against an established baseline (1), through an identifiable extra pass or allocation that might be avoided (3), to independent preliminary evidence against the strongest available rival (5). **Effort** estimates the work to reach a defensible decision. A small local pilot scores 1, a pilot feasible within one cycle scores 2, and several cycles of integration, data preparation or auditing score 4–5.

**Impact = max(reach, depth). Priority = impact × likelihood.** These numbers order work and do not represent probabilities or measured speedups. Among ready items with equal priority, lower effort comes first, then higher likelihood, then the ASCII identifier. At most one item is active. Choosing the next item, recording evidence or closing an item triggers a fresh ranking. Public data establish a workload, while prior implementations reduce the likelihood assigned to beating it.

## Experiments

<a name="indexed-log-windows"></a>

### Sparse reads of compressed logs · compression · Ruby

**In practice.** An alert points to line 80,000 of an archived job log. To see what led up to the failure, the responder asks for lines 79,969 through 80,000. The archive viewer should return those exact 32 lines in order, with their original line endings. An index is worth building only if the later reads justify its construction time and storage.

**API and hypothesis.** `read_lines(archive, first, count)` returns the exact source bytes of that run of lines, including original delimiters. An incident investigator may inspect several short windows in a large archive. Try independently decodable frames that end on a line boundary, with finer row offsets only in frames containing unusually many short lines. Fixed frames, seek tables and blocked gzip are established techniques. The proposed saving is fewer bytes decoded per sparse row query within the same storage budget. [Seekable Zstandard](https://github.com/facebook/zstd/tree/dev/contrib/seekable_format) · [BGZF and its index](https://www.htslib.org/doc/bgzip.html)

**Decision and cost.** Use Loghub HDFS v1 for discovery and Blue Gene/L for confirmation. Take the first eight consecutive blocks of 32,768 lines per source. Freeze 64 deterministic random starts and range lengths of 1 and 32 before timing. Compare multiple frame sizes of seekable Zstandard, BGZF with a row index, and a fixed-frame version of the candidate with the same Ruby binding. A plain file with a newline index is an additional speed and space reference. Charge every index byte against a predeclared cap of 110% of single-frame Zstandard level 3. Measure archive construction and separately time opening plus a full query batch and querying an open archive. Apply the 10% gate to the predeclared open-archive batch against the fastest fitting rival. Report full sizes and build times, including alternatives outside the cap. A win applies to repeated sparse reads on a warm local archive. Estimate two cycles for the adapters and both datasets. [Loghub corpus, access terms and original downloads](https://github.com/logpai/loghub)

<a name="asof-clock-repair"></a>

### Time alignment of station measurements · searching · Python

**In practice.** A wind sample arrives at 10:45 and the station has condition reports stamped 10:00 and 11:00. The analyst attaches the 10:00 record, the latest one available at observation time. With a one-hour tolerance and the same two reports, a 12:05 sample gets a missing match. That keeps future or stale observations out of a historical report.

**API and hypothesis.** `asof_indices(observed, queries, tolerance)` takes two sorted int64 time arrays and returns the last source index at or before each query within tolerance, or −1. Predict the index from the station clock, verify its two neighboring timestamps, and repair a miss with a bounded search followed by ordinary search. A straight sorted merge also needs only one forward pass. Compare against it, NumPy searchsorted, pandas merge_asof and Polars join_asof. Include packing, conversions and allocation of the complete answer from identical array inputs. [NumPy searchsorted](https://numpy.org/doc/stable/reference/generated/numpy.searchsorted.html) · [pandas merge_asof](https://pandas.pydata.org/docs/reference/api/pandas.merge_asof.html) · [Polars join_asof](https://docs.pola.rs/api/python/stable/reference/dataframe/api/polars.DataFrame.join_asof.html)

**Decision and cost.** Match continuous-wind timestamps to the latest standard observation, per station and calendar month, with a one-hour tolerance. Use January through August 2023 at BUZM3 for discovery and January through August 2024 at DESW1 for confirmation. Preserve duplicate timestamps and use the last matching row. Check every answer against a scalar upper-bound search. Gaps, duplicate runs and clock changes can defeat prediction. Apply the 10% gate per station-year. Budget one cycle. [NOAA historical observations](https://www.ndbc.noaa.gov/historical_data.shtml) · [BUZM3 wind](https://www.ndbc.noaa.gov/data/historical/cwind/buzm3c2023.txt.gz) · [BUZM3 standard](https://www.ndbc.noaa.gov/data/historical/stdmet/buzm3h2023.txt.gz) · [DESW1 wind](https://www.ndbc.noaa.gov/data/historical/cwind/desw1c2024.txt.gz) · [DESW1 standard](https://www.ndbc.noaa.gov/data/historical/stdmet/desw1h2024.txt.gz)

<a name="capped-exact-quantiles"></a>

### Exact quantiles of pageview counts · selection · Python

**In practice.** An analyst wants to describe a typical observed page and the high end of hourly traffic. For five page counts of 1, 1, 2, 4 and 20, the proposed rank convention gives a median of 2 and a 90th-percentile count of 4. These cutoffs summarize activity across observed pages. A list of the most popular page titles would require a different output.

**API and hypothesis.** `select_counts(values, ranks)` returns exact unsigned counts at four zero-based order-statistic ranks without modifying the input. Use ranks ⌊p(n−1)⌋ at p = 0.5, 0.9, 0.99 and 0.999. Count small values in a fixed histogram with one overflow bin. Read or partition the tail only for unresolved ranks. Histogram selection and partition are established. The proposal relies on the requested ranks falling below the cap often enough to avoid extra work. [NumPy multi-rank partition](https://numpy.org/doc/stable/reference/generated/numpy.partition.html) · [NumPy bincount](https://numpy.org/doc/stable/reference/generated/numpy.bincount.html)

**Decision and cost.** Take all English Wikipedia desktop rows, project code `en`, at 00:00 UTC on days 1–8 of January 2025 and July 2025, one independent hourly file per group. Use January for discovery. Preserve every observed page row and compare all four values to a full numeric sort. Freeze the cap before timing. Include multi-rank partition, full sort, fitted bincount when memory permits and a compiled capped-histogram control with scalar tail selection. Enforce the same memory ceiling and report peak bytes. Record tail-heavy counterexamples. A pass under the 10% rule covers observed pages and these specified ranks. Budget one cycle after extraction. [Wikimedia definition and CC0 terms](https://dumps.wikimedia.org/other/pageviews/readme.html) · [January files](https://dumps.wikimedia.org/other/pageviews/2025/2025-01/) · [July files](https://dumps.wikimedia.org/other/pageviews/2025/2025-07/)

<a name="exon-union-length"></a>

### Covered length of annotation intervals · intervals · Ruby

**In practice.** Two transcript records on the same chromosome mark bases 100 through 109 and 105 through 114 as exonic. Each record spans ten bases, but their union covers 15 distinct positions. An annotation curator comparing releases can report that covered length without counting the shared five bases twice.

**API and hypothesis.** `covered_length(starts, ends)` returns the exact union length of sorted-start, half-open intervals on one coordinate axis. Count exonic reference bases once across overlapping transcript annotations. When several intervals start inside the current covered run, an exponential search can locate the last such start and a block maximum can advance the end. Compare against the ordinary Ruby scan, the same native binding with a scalar one-pass scan and a compiled block maximum without exponential search. Also run sorted BEDTools merge and sum its output, recording text and process costs separately. BEDTools already merges overlapping intervals. The proposed saving concerns long runs of nested intervals. [BEDTools merge](https://bedtools.readthedocs.io/en/latest/content/tools/merge.html)

**Decision and cost.** Use exon coordinates only from comprehensive CHR GTF for GENCODE human release 47 in discovery and mouse M36 in confirmation, chromosomes 1–8 in each. Convert one-based inclusive coordinates to zero-based half-open endpoints and retain duplicates. Check the scalar answer against an independent endpoint sweep. Include equal starts and separated intervals in adversarial tests. Apply the 10% gate with both inputs already in the same sorted representation. Results would apply to this coordinate query, with parsing and presorting costs reported separately. Estimate one to two cycles. [GENCODE human 47](https://www.gencodegenes.org/human/release_47.html) · [GENCODE mouse M36](https://www.gencodegenes.org/mouse/release_M36.html)

<a name="guarded-json-field"></a>

### Count events by top-level JSON field · parsing · Ruby

**In practice.** A dashboard counts pull-request activity per hour. A record with outer type `PullRequestEvent` adds one. An `IssuesEvent` whose comment happens to contain the text “PullRequestEvent” adds zero. The dashboard counts event records, so two qualifying events for the same pull request contribute two.

**API and hypothesis.** `count_type(ndjson, value)` counts valid UTF-8 JSON-line objects whose unique top-level `type` string equals `value`. Return zero for missing or nonstring fields. Start each line with a bounded recognizer for a fixed, fully checked opening layout and an unescaped type. Once verified, skip directly to its newline. Fall back to a complete standards-conforming field lookup for every unfamiliar layout, escape or whitespace pattern. A match inside a user payload proves nothing about the top-level field. Selective structural and raw filtering are established approaches. The proposed difference is a narrowly guarded prefix within a single Ruby call. [simdjson streaming parser](https://github.com/simdjson/simdjson/blob/master/doc/iterate_many.md) · [Sparser raw filtering](https://github.com/stanford-futuredata/sparser) · [Mison field prediction](https://www.microsoft.com/en-us/research/publication/mison-fast-json-parser-data-analytics/)

**Decision and cost.** Compare Ruby JSON parsing, an in-process simdjson On-Demand batch, Sparser with exact verification, a plain byte-prefix recognizer with the same fallback, and a path-independent native field walker. Run the same buffer and include required line discovery, buffer padding, per-call conversions and scalar return. On each of two GH Archive hours, take the first 32,768 records in eight consecutive groups of 4,096 and query `PullRequestEvent`. Discover on February 3, 2025 at 00:00 UTC and confirm on August 4 at 00:00 UTC. Pin both hashes. Stop if either file is too short or a required control cannot be made semantically equivalent. Verify every group with an independent full JSON decoder and test escaped field names and values, nested decoys and reordered keys. The 10% gate covers decompressed, valid event objects under this single field predicate. Report cold decompression separately and publish aggregate evidence. Budget one cycle for the discovery adapters. [GH Archive format](https://www.gharchive.org/) · [February hour](https://data.gharchive.org/2025-02-03-0.json.gz) · [August hour](https://data.gharchive.org/2025-08-04-0.json.gz)

<a name="threshold-postings"></a>

### Threshold queries on posting lists · sets · Python

**In practice.** Suppose a catalog offers a filter if at least two products would remain. The ID lists `[2, 4, 8]` and `[1, 4, 8, 9]` pass that rule because 4 and 8 match. Raising the threshold to three gives “no.” The caller only needs the decision, which gives a search routine a reason to stop early.

This follow-up asks whether two sorted, unique ID buffers share **at least k elements**. In the completed exact-count experiment, 117 of 199 census pairs had eight or more shared IDs. An early decision is possible on these inputs. That observation is exploratory. It does not measure the proposed query. Compare a block algorithm that can also stop once the remaining intersection cannot reach the target against early-exit SIMD, galloping and scalar kernels with the identical Boolean API. Include PyRoaring's intersection predicate for k=1 and cardinality methods for larger thresholds, with prepared and one-shot callers handled separately. Preregister thresholds 1, 8 and 64, plus the zero, unattainable and maximum-key boundaries. Use the separate `dimension_008` corpus for discovery and reserve `census1881` for confirmation. If the strongest same-contract early-exit method matches it, close this version. [Original pair counts](sets/bracket-count/python/benchmarks/discovery/results/fixtures.csv) · [Upstream corpora](https://github.com/RoaringBitmap/real-roaring-datasets/tree/929d8088817840f43ffaa8592b49373b5a2d43b2)

## Six-hour cycle

| Step | Work and recorded outcome |
|---|---|
| Review | Describe who needs the answer, what input they already have and what the result lets them decide. Review active evidence and the strongest published methods. Choose the highest-ranked ready item when the active slot is free. Revise the ranking when new evidence changes the decision. |
| Preregister | Show a small input and expected answer. Explain which features of the practical problem the benchmark represents. Freeze the API, input representation, data hashes and group selection, controls, benchmark costs, oracle, decision thresholds and fresh confirmation split. If rights or an equivalent baseline remain unresolved, record the blocker. |
| Implement and verify | Implement the smallest candidate and matched controls. Run the independent oracle on full outputs, edge cases and adversarial distributions. Debug on development inputs. |
| Measure | Run paired, randomized discovery in two fresh workers. Include conversion, setup and result materialization required by the public call. Batch short calls, record accumulated time and keep every group. |
| Decide and follow up | Apply the frozen gate. If discovery passes and time permits, test unchanged code on sealed confirmation. Otherwise record the exact next check or close the version. Carry the worked application into the study, language guides and paper, identifying the workload actually timed. Preserve clock, hardware, versions, raw timings, failures and competing methods. Rerank before choosing new work. |

For each worker and each arm, compare the candidate with the fastest applicable independent control on the same input. The median paired **candidate time / fastest control time** must be **≤ 0.90**, and the candidate must strictly win in every preregistered fixture group using that plan's group statistic. Independent oracle disagreement, an omitted applicable control or an unresolved timing prevents qualification. A discovery miss closes that version and keeps confirmation sealed. A change motivated by observed timings needs a new protocol and fresh confirmation. A passed pilot earns further qualification work and does not itself establish a release.

### Following up on a promising mechanism

Every six-hour research run applies this review to the selected algorithm and its affected ports. Record the **strongest check completed**, the **next falsifiable question** and **what would reopen the study**. Prioritize a promising refinement and a new algorithm by the same rule. Keep an unfinished proof or experiment active across cycles when it still has a credible payoff. An unchanged closed study stays available until new evidence gives it a reason to return.

A discovery decision applies to that version, input representation and API. When a candidate loses, inspect how often its shortcut actually fired, which comparator won, and what happened when the shortcut was removed. Carry a plausible change forward with its own falsifier and fresh inputs. Record the concrete reason to stop a line that has exhausted its opportunity. Preserve the distinction between exploratory work informed by old results and independent confirmation.

For Lean, connect the algorithmic invariant to the operations that could invalidate it in real code. Seek counterexamples at boundaries, cover dispatch and fallback, and compare a deliberately broken version with an independent oracle when possible. Revisit an earlier release when a stronger theorem, realistic input or new competitor changes the evidence. The Rust Rank Raster layout check and the expanded Bracket Count model are examples. [Rust word arithmetic and rejected mutation](intervals/rank-raster-profile/python/benchmarks/native-layout/) · [Set-intersection proof](sets/bracket-count/BracketCount.lean)

### Daily housekeeping

After advancing the experiment, the first six-hour run due on each America/Chicago calendar date performs one rotating check, capped at ten minutes. From the repository root, run `python3 prioritization/research-queue/python/housekeeping.py --due`. Record the date, check, evidence and actual outcome in the [housekeeping ledger](prioritization/research-queue/housekeeping.json). Preserve published version pins. Record longer improvements as evidence-backed issues or queue items and spend the rest of the cycle on research. Later runs that day continue their experiments. The six-hour process owns this check.

## Completed studies

C# Exact Slot Sort finished this pass. It won 11 of 12 constructed comparisons and 0 of 72 public comparisons, including repeated workers on the same public inputs. Its source remains available for research. The catalog already covers five sorting and five grid-origin studies, including a stable-merge transfer experiment. Reopening a closed question requires a changed workload, contract or credible newly documented mechanism. [C# public results and controls](sorting/exact-slot-sort/csharp/benchmarks/README.md) · [Stable-merge transfer](intervals/rank-raster-profile/python/benchmarks/stable-merge-transfer/) · [Algorithm catalog](README.md)

<a name="bracket-count"></a>

### Bracket Count · sets · Python

**In practice.** A catalog showing the count next to “blue” after a shopper selects “in stock” needs the exact overlap of two sets of product IDs. The census posting lists in this study provide recorded index data for testing that operation. The measurements cover exact counts on those lists.

**API and hypothesis.** Count common values in two sorted, duplicate-free, contiguous native-endian uint32 buffers. A search service doing a one-off filter intersection can use its posting lists directly. Clip their common value range, use ranks and endpoints to certify an uninterrupted run, then fall back to merge or galloping search. Roaring and SIMD intersections already exploit local structure. The question is whether this extra run check repays its cost on actual unpacked lists. [CRoaring paper](https://arxiv.org/abs/1709.07821) · [SIMD intersection implementations](https://github.com/lemire/SIMDCompressionAndIntersection)

**Decision and cost.** The frozen discovery uses 199 numerically adjacent posting-list pairs from `census-income.zip`, partitioned into eight groups. The two fresh workers compare ten one-shot controls, including matched native variants, sets, NumPy and PyRoaring. Count construction inside the call for each control that needs it. Separately report already-built PyRoaring for repeat queries. Discovery closed this version. The independent workers missed all eight groups, so `weather_sept_85.zip` remains sealed. Repeated-query performance and other integer types require separate evidence. Budget about three hours for discovery. [Frozen discovery protocol](https://github.com/xdlbx/algorithms/blob/1989927694299165f38351425a354a0cd2bcfe0e/sets/bracket-count/python/benchmarks/discovery/PLAN.md) · [Public index datasets](https://github.com/RoaringBitmap/real-roaring-datasets) · [PyRoaring cardinality API](https://pyroaringbitmap.readthedocs.io/en/latest/)

**Outcome.** Bracket Count took 1.5391× and 1.5970× the fastest control’s time on the median pair in the two workers. It won 9 of 199 and 10 of 199 pairs, respectively, and zero of eight groups in either worker. Only two pairs triggered the density certificate, both on singleton ranges. The independent replay checked all 199 expected counts and 14,328 scheduled batches. The native four-lane NEON method was most often the fastest control. [Frozen raw results, code and replay](https://github.com/xdlbx/algorithms/tree/7fc156bf287f2bb5a3e464c5a87c5e0e3ef17cd0/sets/bracket-count/python/benchmarks/discovery)

On November 28, 2026, the first expanded ranking selected **Road Frontier Tiles**. It tied sparse compressed-log reads at 10 points. A smaller estimated discovery effort broke the tie. The graph experiment starts with Pennsylvania road junctions and reserves California for independent confirmation. The selection log initially transposed the state names. It was corrected to match the original queue entry before either graph was opened. [Correction and timestamp](https://github.com/xdlbx/algorithms/commit/cdb1e5a280744599dc778de08518fbff2b950038) [Pennsylvania workload](https://snap.stanford.edu/data/roadNet-PA.html) · [GAP Benchmark Suite](https://github.com/sbeamer/gapbs) · [Published test plan](https://github.com/xdlbx/algorithms/blob/9fb8faccb9f647139a474d31fc712a1df094dd74/graphs/road-frontier-tiles/cpp/discovery/PLAN.md)

Road Frontier Tiles subsequently lost all eight Pennsylvania discovery roots in both workers. It took 35.9% and 37.5% more time than the fastest comparator at the paired medians. The ordinary level frontier led 13 of 16 worker/root comparisons, and FIFO led three. Sorting the frontier and using genuine GAPBS and LAGraph controls also failed to rescue the tiling hypothesis. The California graph remains available for an independently justified future test. [Raw graph measurements and reproducible controls](graphs/road-frontier-tiles/cpp/discovery/)

<a name="road-frontier-tiles"></a>

### Complete distances on road networks · graphs · C++

**In practice.** A map editor can check the two-segment neighborhood of a junction and identify disconnected parts of a road extract from a single array of hop counts. A junction reached through one intermediate junction has distance two. Estimating driving time would require weights for the road segments.

**API and hypothesis.** `distances(csr, source)` returns the unweighted hop count for every vertex, with −1 for unreachable vertices. On a sparse road graph, collect each level's frontier in small vertex-ID tiles and visit only touched tiles to improve adjacency and distance-array locality. Set distances when a vertex is first enqueued. A simple queue and direction-optimizing traversal already avoid substantial work. Include both, a per-level frontier sort, the same traversal without tiles and SuiteSparse/LAGraph level-only BFS. For GAPBS, time a distance-producing adaptation as well as the public parent-producing kernel with its full result conversion. [GAP Benchmark Suite](https://github.com/sbeamer/gapbs) · [LAGraph breadth-first search](https://github.com/GraphBLAS/LAGraph)

**Decision and cost.** Use all edges of Stanford SNAP's Pennsylvania road graph for discovery and California for confirmation. Symmetrize and deduplicate consistently. Retain original vertex-ID order. Pick eight roots per graph at the midpoints of eight equal-count strata of sorted nonisolated IDs. Use a simple FIFO oracle to verify every output distance. The primary is a repeated-root, single-thread query from each library's prepared representation. Report construction time, graph and workspace bytes, and each implementation's default parallel run separately. Freeze the tile width before discovery. Apply the 10% gate across all eight roots in each arm. Small frontiers and poorly localized IDs can make extra bookkeeping slower. The result would concern hop counts on this road input class. These SNAP inputs are outside the official GAP scoring suite. Estimate one to two cycles. [Pennsylvania road network](https://snap.stanford.edu/data/roadNet-PA.html) · [California road network](https://snap.stanford.edu/data/roadNet-CA.html)
