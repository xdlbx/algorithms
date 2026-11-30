# Algorithm research queue

<!-- ranked-queue:start -->

| Rank | Score | Use and test plan |
| --- | --- | --- |
| Active | **12** (4×3)<br>Effort&nbsp;2 | [Count trips paid by a selected set of payment methods.](prioritization/research-queue/briefs.md#dictionary-count) |
| 1 | **12** (4×3)<br>Effort&nbsp;2 | [Report source locations to editor clients that use UTF-16 columns.](prioritization/research-queue/briefs.md#editor-column-batch) |
| 2 | **9** (3×3)<br>Effort&nbsp;2 | [Measure how much of a labeled object survives a crop.](prioritization/research-queue/briefs.md#mask-window-area) |
| 3 | **8** (4×2)<br>Effort&nbsp;2 | [Tell a rider whether waiting for a later express service gets them there sooner.](prioritization/research-queue/briefs.md#overtaking-departures) |
| 4 | **8** (4×2)<br>Effort&nbsp;2 | [Turn repeated interactions into a weighted adjacency matrix.](prioritization/research-queue/briefs.md#temporal-edge-coalesce) |
| 5 | **8** (4×2)<br>Effort&nbsp;2 | [Find the highest temperature in each complete trailing observation window.](prioritization/research-queue/briefs.md#trailing-window-max) |
| 6 | **8** (4×2)<br>Effort&nbsp;2 | [Count how many records satisfy three category filters together.](prioritization/research-queue/briefs.md#triple-facet-cardinality) |
| 7 | **8** (4×2)<br>Effort&nbsp;3 | [Advance a search cursor to the first document at or beyond a target.](prioritization/research-queue/briefs.md#compressed-posting-seek) |
| 8 | **8** (4×2)<br>Effort&nbsp;3 | [Count each covered exon base once.](#exon-union-length) |
| 9 | **8** (4×2)<br>Effort&nbsp;3 | [Truncate text to a byte budget without breaking a visible character.](prioritization/research-queue/briefs.md#grapheme-prefix-budget) |
| 10 | **8** (4×2)<br>Effort&nbsp;3 | [Locate the first matching or larger record for many index lookups.](prioritization/research-queue/briefs.md#probe-run-lower-bounds) |
| 11 | **8** (4×2)<br>Effort&nbsp;3 | [Count closed triples in an undirected collaboration network.](prioritization/research-queue/briefs.md#triangle-prefix-reuse) |
| 12 | **8** (4×2)<br>Effort&nbsp;4 | [Read machine-generated decimal measurements with exact IEEE 754 rounding.](prioritization/research-queue/briefs.md#decimal-batch-parse) |
| 13 | **8** (4×2)<br>Effort&nbsp;4 | [Assign mapped places to administrative areas, including boundary points.](prioritization/research-queue/briefs.md#polygon-cell-covers) |
| 14 | **6** (3×2)<br>Effort&nbsp;2 | [Count matching catalog records throughout a dashboard’s ID ranges.](prioritization/research-queue/briefs.md#bitmap-window-counts) |
| 15 | **6** (3×2)<br>Effort&nbsp;2 | [Build exact per-viewer recommendation shortlists with reproducible ties.](prioritization/research-queue/briefs.md#bounded-rating-top-k) |
| 16 | **6** (3×2)<br>Effort&nbsp;2 | [Tag source files with the diagnostic and logging strings they contain.](prioritization/research-queue/briefs.md#document-pattern-presence) |
| 17 | **6** (3×2)<br>Effort&nbsp;2 | [Count how often the recorded payment state changes between consecutive trips.](prioritization/research-queue/briefs.md#run-boundary-changes) |
| 18 | **6** (3×2)<br>Effort&nbsp;2 | [Show a filter if enough products match.](#threshold-postings) |
| 19 | **6** (3×2)<br>Effort&nbsp;2 | [Identify weather stations with the longest hole in daily coverage.](prioritization/research-queue/briefs.md#weather-observation-gaps) |
| 20 | **6** (3×2)<br>Effort&nbsp;3 | [Count station measurements of one kind directly from an archived CSV stream.](prioritization/research-queue/briefs.md#bounded-csv-count) |
| 21 | **6** (3×2)<br>Effort&nbsp;3 | [Find durable clusters in a collaboration graph using vertex core numbers.](prioritization/research-queue/briefs.md#core-bucket-peeling) |
| 22 | **6** (3×2)<br>Effort&nbsp;3 | [Measure source churn between successive versions of a file.](prioritization/research-queue/briefs.md#minimal-line-edit-count) |
| 23 | **6** (3×2)<br>Effort&nbsp;3 | [Find spelling suggestions for a place-name lookup without losing matches.](prioritization/research-queue/briefs.md#name-cutoff-search) |
| 24 | **6** (3×2)<br>Effort&nbsp;3 | [Locate the nearest mapped feature in a local projected coordinate grid.](prioritization/research-queue/briefs.md#neighbor-cell-batches) |
| 25 | **6** (3×2)<br>Effort&nbsp;3 | [Identify junctions affected by multiple neighboring closures.](prioritization/research-queue/briefs.md#sparse-active-rows) |

**Why rank 1?** A bitmap count can replace repeated transcoding for sorted offsets, although an existing line index already caches non-ASCII locations.

Score multiplies impact by likelihood. Impact is the higher of reach and depth. Ties go to lower effort, then higher likelihood, then permanent ID in ASCII order.

The active experiment keeps its slot. Ranks apply to the ready work behind it.

<details>
<summary>Compare all ratings, IDs and primary sources</summary>

| Rank | Reach | Depth | Impact | Likelihood | Effort | Score | Candidate and sources |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Active | 4 | 4 | 4 | 3 | 2 | 12 | `dictionary-count` · Count accepted values in an encoded column (aggregation) · [1](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [2](https://arrow.apache.org/docs/python/generated/pyarrow.compute.is_in.html) · [3](https://github.com/apache/arrow/blob/main/cpp/src/arrow/compute/kernels/scalar_set_lookup.cc) · [4](https://duckdb.org/docs/1.5/internals/vector) · [5](https://db.cs.cmu.edu/papers/2021/ngom-damon2021.pdf) |
| 1 | 3 | 4 | 4 | 3 | 2 | 12 | `editor-column-batch` · Translate batches of UTF-8 editor columns to UTF-16 (text) · [1](https://microsoft.github.io/language-server-protocol/specifications/lsp/3.17/specification/) · [2](https://github.com/rust-lang/rust-analyzer) · [3](https://github.com/microsoft/TypeScript) · [4](https://github.com/ruby/ruby) · [5](https://rust-lang.github.io/rust-analyzer/line_index/index.html) |
| 2 | 3 | 3 | 3 | 3 | 2 | 9 | `mask-window-area` · Count foreground pixels inside an annotation crop (imaging) · [1](https://cocodataset.org/#download) · [2](https://github.com/cocodataset/cocoapi/blob/master/common/maskApi.c) |
| 3 | 2 | 4 | 4 | 2 | 2 | 8 | `overtaking-departures` · Find the earliest direct arrival after a departure deadline (searching) · [1](https://gtfs.org/documentation/schedule/reference/) · [2](https://cdn.mbta.com/archive/archived_feeds.txt) · [3](https://duckdb.org/2025/02/19/asof-plans) |
| 4 | 3 | 4 | 4 | 2 | 2 | 8 | `temporal-edge-coalesce` · Count repeated graph edges in an exact sparse snapshot (sparse-matrices) · [1](https://snap.stanford.edu/data/sx-stackoverflow.html) · [2](https://snap.stanford.edu/data/wiki-talk-temporal.html) · [3](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.coo_matrix.sum_duplicates.html) · [4](https://github.com/DrTimothyAldenDavis/GraphBLAS) |
| 5 | 3 | 4 | 4 | 2 | 2 | 8 | `trailing-window-max` · Compute repeated trailing maxima in daily series (time-series) · [1](https://www.ncei.noaa.gov/pub/data/ghcn/daily/by_year/) · [2](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.maximum_filter1d.html) |
| 6 | 3 | 4 | 4 | 2 | 2 | 8 | `triple-facet-cardinality` · Count three simultaneous bitmap filters (sets) · [1](https://github.com/RoaringBitmap/CRoaring/blob/master/include/roaring/roaring.h) · [2](https://github.com/RoaringBitmap/real-roaring-datasets) |
| 7 | 3 | 4 | 4 | 2 | 3 | 8 | `compressed-posting-seek` · Find successor IDs in delta-compressed postings (compression) · [1](https://github.com/RoaringBitmap/real-roaring-datasets) · [2](https://github.com/lemire/streamvbyte) · [3](https://github.com/fast-pack/FastPFOR) · [4](https://github.com/RoaringBitmap/CRoaring/blob/master/include/roaring/roaring.h) |
| 8 | 2 | 4 | 4 | 2 | 3 | 8 | `exon-union-length` · Sum covered positions in sorted annotation intervals (intervals) · [1](https://www.gencodegenes.org/human/release_47.html) · [2](https://www.gencodegenes.org/mouse/release_M36.html) · [3](https://bedtools.readthedocs.io/en/latest/content/tools/merge.html) · [4](https://bedops.readthedocs.io/en/latest/content/summary.html) |
| 9 | 4 | 3 | 4 | 2 | 3 | 8 | `grapheme-prefix-budget` · Find the longest grapheme-safe UTF-8 prefix (text) · [1](https://www.unicode.org/reports/tr29/) · [2](https://unicode-org.github.io/icu/userguide/boundaryanalysis/) · [3](https://github.com/UniversalDependencies/UD_English-EWT) · [4](https://github.com/UniversalDependencies/UD_French-GSD) · [5](https://www.unicode.org/Public/17.0.0/ucd/auxiliary/GraphemeBreakTest.txt) |
| 10 | 4 | 4 | 4 | 2 | 3 | 8 | `probe-run-lower-bounds` · Locate batches of clustered ordered keys (searching) · [1](https://github.com/learnedsystems/SOSD) · [2](https://pgm.di.unipi.it/) · [3](https://github.com/learnedsystems/RadixSpline) · [4](https://github.com/learnedsystems/SOSD/blob/master/scripts/download.sh) |
| 11 | 3 | 4 | 4 | 2 | 3 | 8 | `triangle-prefix-reuse` · Reuse shared adjacency prefixes when counting triangles (graphs) · [1](https://snap.stanford.edu/data/ca-GrQc.html) · [2](https://snap.stanford.edu/data/ca-HepTh.html) · [3](https://github.com/sbeamer/gapbs) · [4](https://github.com/GraphBLAS/LAGraph) |
| 12 | 4 | 4 | 4 | 2 | 4 | 8 | `decimal-batch-parse` · Parse same-scale decimal runs to binary64 (parsing) · [1](https://github.com/fastfloat/float-data) · [2](https://github.com/fastfloat/fast_float) |
| 13 | 3 | 4 | 4 | 2 | 4 | 8 | `polygon-cell-covers` · Classify point batches against prepared map boundaries (geometry) · [1](https://github.com/nvkelso/natural-earth-vector/tree/master/10m_cultural) · [2](https://libgeos.org/usage/c_api/) · [3](https://shapely.readthedocs.io/en/stable/reference/shapely.prepare.html) · [4](https://shapely.readthedocs.io/en/stable/strtree.html) |
| 14 | 3 | 3 | 3 | 2 | 2 | 6 | `bitmap-window-counts` · Count set members in batches of numeric windows (sets) · [1](https://github.com/RoaringBitmap/CRoaring/blob/master/include/roaring/roaring.h) · [2](https://github.com/RoaringBitmap/real-roaring-datasets) |
| 15 | 3 | 3 | 3 | 2 | 2 | 6 | `bounded-rating-top-k` · Return the most highly rated items per viewer (selection) · [1](https://files.grouplens.org/datasets/movielens/) · [2](https://duckdb.org/2024/10/25/topn) |
| 16 | 3 | 3 | 3 | 2 | 2 | 6 | `document-pattern-presence` · Report which literal patterns occur in each file (text) · [1](https://github.com/BurntSushi/aho-corasick) · [2](https://github.com/ruby/ruby) · [3](https://github.com/python/cpython) |
| 17 | 3 | 3 | 3 | 2 | 2 | 6 | `run-boundary-changes` · Count state changes in a nullable event column (aggregation) · [1](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [2](https://arrow.apache.org/docs/python/generated/pyarrow.compute.run_end_encode.html) |
| 18 | 3 | 3 | 3 | 2 | 2 | 6 | `threshold-postings` · Decide whether two posting lists share at least k IDs (sets) · [1](https://github.com/RoaringBitmap/real-roaring-datasets/tree/929d8088817840f43ffaa8592b49373b5a2d43b2) · [2](https://github.com/xdlbx/algorithms/blob/7fc156bf287f2bb5a3e464c5a87c5e0e3ef17cd0/sets/bracket-count/python/benchmarks/discovery/results/fixtures.csv) · [3](https://pyroaringbitmap.readthedocs.io/en/latest/) · [4](https://github.com/RoaringBitmap/CRoaring/blob/master/include/roaring/roaring.h) |
| 19 | 2 | 3 | 3 | 2 | 2 | 6 | `weather-observation-gaps` · Find the longest run of missing observation dates (time-series) · [1](https://www.ncei.noaa.gov/pub/data/ghcn/daily/by_year/) · [2](https://numpy.org/doc/stable/reference/generated/numpy.diff.html) · [3](https://duckdb.org/docs/stable/sql/functions/window_functions) |
| 20 | 3 | 3 | 3 | 2 | 3 | 6 | `bounded-csv-count` · Count matching field values in quoted CSV records (parsing) · [1](https://www.ncei.noaa.gov/pub/data/ghcn/daily/by_year/) · [2](https://github.com/ruby/csv) · [3](https://arrow.apache.org/docs/python/csv.html) · [4](https://duckdb.org/docs/stable/data/csv/overview) |
| 21 | 3 | 3 | 3 | 2 | 3 | 6 | `core-bucket-peeling` · Reduce repeated bucket updates during exact core peeling (graphs) · [1](https://snap.stanford.edu/data/ca-GrQc.html) · [2](https://snap.stanford.edu/data/ca-HepTh.html) · [3](https://igraph.org/c/html/latest/igraph-Structural.html#igraph_coreness) · [4](https://github.com/GraphBLAS/LAGraph) |
| 22 | 3 | 3 | 3 | 2 | 3 | 6 | `minimal-line-edit-count` · Compute the minimum line insertions and deletions across revisions (text) · [1](https://git-scm.com/docs/git-diff) · [2](https://github.com/git/git/tree/master/xdiff) · [3](https://github.com/ruby/ruby) · [4](https://github.com/python/cpython) |
| 23 | 3 | 3 | 3 | 2 | 3 | 6 | `name-cutoff-search` · Retrieve all place names within a fixed edit radius (text) · [1](https://github.com/nvkelso/natural-earth-vector/tree/master/10m_cultural) · [2](https://github.com/rapidfuzz/RapidFuzz) · [3](https://lucene.apache.org/core/9_12_1/core/org/apache/lucene/util/automaton/LevenshteinAutomata.html) |
| 24 | 3 | 3 | 3 | 2 | 3 | 6 | `neighbor-cell-batches` · Find exact nearest map features for clustered requests (geometry) · [1](https://github.com/nvkelso/natural-earth-vector/tree/master/10m_cultural) · [2](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.cKDTree.query.html) · [3](https://shapely.readthedocs.io/en/stable/strtree.html) |
| 25 | 3 | 3 | 3 | 2 | 3 | 6 | `sparse-active-rows` · Find graph vertices with at least k active neighbors (sparse-matrices) · [1](https://sparse.tamu.edu/SNAP/roadNet-CA) · [2](https://sparse.tamu.edu/SNAP/roadNet-PA) · [3](https://docs.scipy.org/doc/scipy/reference/sparse.html) · [4](https://github.com/DrTimothyAldenDavis/GraphBLAS) |

</details>

1 active · 25 ready · 0 blocked · 7 closed.

<details>
<summary>Blocked and closed studies</summary>

- **Closed.** [Match each wind sample to its latest station report.](#asof-clock-repair)
- **Closed.** [Show how many products match two catalog filters.](#bracket-count)
- **Closed.** [Find percentiles of hourly Wikipedia page views.](#capped-exact-quantiles)
- **Closed.** [Count pull-request events per hour.](#guarded-json-field)
- **Closed.** [Test the faster event counter on independently chosen hours.](#guarded-json-replication)
- **Closed.** [Read lines around an error in archived logs.](#indexed-log-windows)
- **Closed.** [Find disconnected road junctions and count hops to reachable ones.](#road-frontier-tiles)

</details>

<!-- ranked-queue:end -->

Follow a row to see an example and the planned comparison. [Six-hour cycle](#six-hour-cycle) · [Completed studies](#completed-studies) · [Ranking tool](prioritization/research-queue/) · [Candidate ledger](prioritization/research-queue/candidates.json)

## How to read the scores

Each rating runs from 1 to 5. A bottleneck in one specialist workflow can rank as highly as a problem many people encounter. Likelihood reflects the evidence for beating the strongest existing method.

<details>
<summary>How to assign a rating</summary>

| Rating | 1 | 3 | 5 |
|---|---|---|---|
| Reach | Single workflow | Recurs in one ecosystem | Common across ecosystems |
| Depth | Small convenience | Material recurring cost | Repeated CPU, memory or I/O bottleneck |
| Likelihood | Little evidence against the baseline | A pass or allocation looks avoidable | Independent preliminary evidence against the strongest rival |

Effort is 1 for a small local pilot, 2 for a pilot feasible in one cycle, and 4–5 for several cycles of integration, data preparation or auditing. Priority ranges from 1 to 25. It orders experiments before any speedup has been measured.

</details>

## Experiments

**November 29, 18:04 Chicago** · Dictionary Count takes the next slot after reviewing Arrow's membership kernel, DuckDB's dictionary vectors, and rust-analyzer's existing line index. Both leading studies retain score 12 and effort 2. The ID tie-break selects Dictionary Count. [Frozen study protocol](aggregation/dictionary-count/python/benchmarks/PREREGISTRATION.md)

Each example gives a small input and the answer a caller needs.

<a name="exon-union-length"></a>

### Covered length of annotation intervals · intervals · Ruby

A curator comparing two genome annotations needs to count each exonic base once. Records spanning bases 100–109 and 105–114 on one chromosome cover 15 distinct bases because five positions overlap.

<details>
<summary>Inputs, controls and decision rule</summary>

**API and hypothesis.** `covered_length(starts, ends)` returns the exact union length of sorted-start, half-open intervals on one coordinate axis. Count exonic reference bases once across overlapping transcript annotations. When several intervals start inside the current covered run, an exponential search can locate the last such start and a block maximum can advance the end. Compare against the ordinary Ruby scan, the same native binding with a scalar one-pass scan and a compiled block maximum without exponential search. Also run sorted BEDTools merge and sum its output, recording text and process costs separately. BEDTools already merges overlapping intervals. The proposed saving concerns long runs of nested intervals. [BEDTools merge](https://bedtools.readthedocs.io/en/latest/content/tools/merge.html)

**Decision and cost.** Use exon coordinates only from comprehensive CHR GTF for GENCODE human release 47 in discovery and mouse M36 in confirmation, chromosomes 1–8 in each. Convert one-based inclusive coordinates to zero-based half-open endpoints and retain duplicates. Check the scalar answer against an independent endpoint sweep. Include equal starts and separated intervals in adversarial tests. Apply the reproducible speed rule with both inputs already in the same sorted representation. Results would apply to this coordinate query, with parsing and presorting costs reported separately. Estimate one to two cycles. [GENCODE human 47](https://www.gencodegenes.org/human/release_47.html) · [GENCODE mouse M36](https://www.gencodegenes.org/mouse/release_M36.html)

</details>

<a name="guarded-json-field"></a>

### Count events by top-level JSON field · parsing · Ruby

A dashboard counts pull-request events per hour. A record whose top-level type is `PullRequestEvent` adds one. An `IssuesEvent` mentioning that same text in a comment adds zero. Two qualifying events on one pull request add two.

**Discovery closed under the original rule.** The ARM64 refinement saved 7.9–9.5% at the paired medians. All four workers missed their frozen 10% threshold. Their worker and group medians all favored the candidate, so the new rule warrants a fresh trial. [Study](parsing/guarded-json-field/) · [Paper](parsing/guarded-json-field/Guarded-JSON-Field.pdf)

<details>
<summary>Inputs, controls and decision rule</summary>

**API and hypothesis.** `count_type(ndjson, value)` counts valid UTF-8 JSON-line objects whose unique top-level `type` string equals `value`. Return zero for missing or nonstring fields. Start each line with a bounded recognizer for a fixed, fully checked opening layout and an unescaped type. Once verified, skip directly to its newline. Fall back to a complete standards-conforming field lookup for every unfamiliar layout, escape or whitespace pattern. A match inside a user payload proves nothing about the top-level field. Selective structural and raw filtering are established approaches. The proposed difference is a narrowly guarded prefix within a single Ruby call. [simdjson streaming parser](https://github.com/simdjson/simdjson/blob/master/doc/iterate_many.md) · [Sparser raw filtering](https://github.com/stanford-futuredata/sparser) · [Mison field prediction](https://www.microsoft.com/en-us/research/publication/mison-fast-json-parser-data-analytics/)

Before timing, independently validate that sampled records have at most one decoded top-level `type` key. Treat uniqueness as an explicit input precondition. If a raw-input API also accepts duplicate keys, freeze its duplicate semantics and include whatever validation or scan it needs in the timed call. [JSON object-name interoperability](https://www.rfc-editor.org/rfc/rfc8259.html#section-4)

Test a key written as `"t\u0079pe"` and an escaped type value. Both must count like their decoded equivalents. In the simdjson control, use decoded-key iteration or a decoded fallback when raw-key lookup misses. [simdjson On-Demand field lookup](https://github.com/simdjson/simdjson/blob/master/doc/ondemand_design.md)

**Decision and cost.** Compare Ruby JSON parsing, an in-process simdjson On-Demand batch, Sparser with exact verification, a plain byte-prefix recognizer with the same fallback, and a path-independent native field walker. Run the same buffer and include required line discovery, buffer padding, per-call conversions and scalar return. On each of two GH Archive hours, take the first 32,768 records in eight consecutive groups of 4,096 and query `PullRequestEvent`. Discover on February 3, 2025 at 00:00 UTC and confirm on August 4 at 00:00 UTC. Pin both hashes. Stop if either file is too short or a required control cannot be made semantically equivalent. Verify every group with an independent full JSON decoder and test escaped field names and values, nested decoys and reordered keys. The 10% gate covers decompressed, valid event objects under this single field predicate. Report cold decompression separately and publish aggregate evidence. Budget one cycle for the discovery adapters. [GH Archive format](https://www.gharchive.org/) · [February hour](https://data.gharchive.org/2025-02-03-0.json.gz) · [August hour](https://data.gharchive.org/2025-08-04-0.json.gz)

</details>

<a name="guarded-json-replication"></a>

### Confirm the Ruby event counter on fresh hours · parsing · Ruby

**Closed at confirmation.** Every March worker passed. Every October worker lost after the archived opening changed from eleven digits to ten. A two-width diagnostic restored the October lead and lost the March comparisons. [Replication protocol](parsing/guarded-json-field/ruby/benchmarks/REPLICATION.md) · [Study and results](parsing/guarded-json-field/)

Freeze the checked ARM64 counter and the complete native Ruby call. One `PullRequestEvent` followed by an issue record returns **1**. Use previously untimed March 8 and October 15, 2025 GH Archive hours as candidates for prospectively pinned discovery and confirmation. Benchmark the plain and general recognizers with the same line scanner, published Sparser search, RapidJSON SAX and simdjson On-Demand. Check whether a NOSJ batch adapter can match the decoded-key contract. Report the layout coverage, unresolved timing and every group result. Stop if a worker or group fails to show a resolved advantage. [Original evidence and next question](parsing/guarded-json-field/#release-decision-and-follow-up)

<a name="threshold-postings"></a>

### Threshold queries on posting lists · sets · Python

A catalog shows a filter when at least two products would remain. The ID lists `[2, 4, 8]` and `[1, 4, 8, 9]` qualify because 4 and 8 appear in both. Raise the threshold to three and the filter disappears.

<details>
<summary>Inputs, controls and decision rule</summary>

This follow-up asks whether two sorted, unique ID buffers share **at least k elements**. In the completed exact-count experiment, 117 of 199 census pairs had eight or more shared IDs. An early decision is possible on these inputs. That observation is exploratory. It does not measure the proposed query. Compare a block algorithm that can also stop once the remaining intersection cannot reach the target against early-exit SIMD, galloping and scalar kernels with the identical Boolean API. Include PyRoaring's intersection predicate for k=1 and cardinality methods for larger thresholds, with prepared and one-shot callers handled separately. Preregister thresholds 1, 8 and 64, plus the zero, unattainable and maximum-key boundaries. Use the separate `dimension_008` corpus for discovery and reserve `census1881` for confirmation. If the strongest same-contract early-exit method matches it, close this version. [Original pair counts](sets/bracket-count/python/benchmarks/discovery/results/fixtures.csv) · [Upstream corpora](https://github.com/RoaringBitmap/real-roaring-datasets/tree/929d8088817840f43ffaa8592b49373b5a2d43b2)

</details>

## Six-hour cycle

Start with the queue review on every manual and scheduled research run. Then verify and benchmark the selected study before auditing its outcome.

### Start-of-run queue review

1. Fetch the current ledger and check who owns existing work. Research promising new problems and refinements using original papers, maintained implementations and public workloads.
2. Keep at least **25 runnable studies** across active and ready entries. Give each a real use case, exact output, strongest applicable controls, public input and a testable path to improvement. When a study finishes or becomes blocked, add a researched replacement as needed.
3. Reassess impact, likelihood and effort. Record why the ordering changes or still holds. Regenerate the ranking, run its check and select the highest-ranked runnable study. If the evidence changes the priority of active work, preserve its results and coordinate the handoff before claiming the next study.

<details>
<summary>Experiment steps and the release speed rule</summary>

| Step | Work and recorded outcome |
|---|---|
| Review | Complete the start-of-run queue review. Check who needs the answer, what input they already have and what the result lets them decide. |
| Preregister | Show a small input and expected answer. Explain which features of the practical problem the benchmark represents. Freeze the API, input representation, data hashes and group selection, controls, benchmark costs, oracle, decision thresholds and fresh confirmation split. If rights or an equivalent baseline remain unresolved, record the blocker. |
| Implement and verify | Implement the smallest candidate and matched controls. Run the independent oracle on full outputs, edge cases and adversarial distributions. Debug on development inputs. |
| Measure | Run paired, randomized discovery in two fresh workers. Include conversion, setup and result materialization required by the public call. Batch short calls, record accumulated time and keep every group. |
| Decide and follow up | Apply the frozen gate. If discovery passes and time permits, test unchanged code on sealed confirmation. Otherwise record the exact next check or close the version. Carry the worked application into the study, language guides and paper, identifying the workload actually timed. Preserve clock, hardware, versions, raw timings, failures and competing methods. Rerank before choosing new work. |

For new plans, any reproducible improvement can qualify. In each worker and arm, the median paired **candidate time / fastest applicable independent control time** must be **strictly less than 1.00**. Every preregistered fixture group must also favor the candidate by its frozen statistic. Include the full public API cost and require independent confirmation on fresh inputs. Ties, results within timing resolution or instability, oracle disagreements and missing applicable controls fail the gate. A discovery miss closes that version and keeps confirmation sealed. A passed pilot earns further qualification work.

Keep the recorded decision under each study's original protocol. Replay older evidence under the current rule and report which groups and workers change status. When a prior loss becomes a lead, preregister fresh evidence before changing its release verdict. Record the speedup, its variability, the caller's workload and any costs or limitations in the README and paper.

</details>

### Following up on a promising mechanism

Revisit a failed Lean proof or benchmark while there is a concrete change worth testing. Record what you tried, the strongest check completed, and the reason to continue or stop. Rank promising refinements alongside new ideas.

Treat deep optimization and proof refinement as part of each study. Review the strongest same-contract controls, measure which costs dominate the complete call, and isolate the benefit of each credible change with an ablation. Where the measured costs warrant it, inspect allocation, data layout, dispatch, compiler output, instruction selection or runtime boundaries. Carry promising lines across runs. Close a line when the evidence identifies a constraint or lack of remaining headroom, and record what would reopen it.

Complete and record at least **ten distinct refinement passes per research run** across the Lean model and its implementations. Each pass states an improvement question, the check or experiment, and its outcome. A pass may strengthen a claim, produce a counterexample, measure a change, or rule out a specific idea from evidence. Repeating an unchanged check does not count as another pass. Keep fresh confirmation data sealed during exploratory passes.

<details>
<summary>Follow-up measurements and Lean checks</summary>

Apply this review on every six-hour research run to the active algorithm and its affected ports. Keep a promising revision active across cycles when its next check could change the decision.

Assign substantive algorithm design, implementation, optimization, proof and experimental analysis to a specialist. Give difficult packaging or integration and consequential release audits to an appropriately specialized reviewer. The coordinator owns work selection, routine builds, publication and light integration.

| What happened | What to do next |
|---|---|
| A theorem fails or its assumptions exclude supported inputs | Minimize a counterexample and check it against the executable contract. If the invariant is false, revise the algorithm and prove the revised invariant. If the statement or proof is the problem, repair it against the intended contract. Add the case as a regression and recheck dispatch, fallback and boundary conditions that the change touches. |
| Lean passes and the benchmark loses | Inspect the winning control, costs and ablations. If a plausible mechanism can close the measured gap, build the smallest version that tests it. Update the affected Lean model and proofs when behavior or assumptions change. Time the revised version under a frozen plan and reserve fresh inputs for independent confirmation. |
| The evidence supports stopping | Record the specific constraint, exhausted mechanism, or missing prerequisite and what evidence would reopen the study. If another direction offers a better use of the next cycle, rerank it. |

Report mathematical proof, executable agreement and performance evidence separately. When feasible, verify that a deliberately broken version fails its proof or an independent executable check. Revisit previously closed work when new inputs, a stronger theorem or a competitor materially changes the case. Line Seek is an example of stopping based on an ablation: removing checkpoints still exceeded the storage cap in seven of eight fixtures. [Line Seek comparison](compression/line-seek/#performance-comparisons) · [Rust arithmetic and rejected mutation](intervals/rank-raster-profile/python/benchmarks/native-layout/) · [Set-intersection proof](sets/bracket-count/BracketCount.lean)

</details>

### End-of-run audit

Close every research run, scheduled or manual, by checking the work it touched and reviewing what the queue should run next. Carry unfinished work forward with its evidence and the exact next check.

<details>
<summary>Run closeout and queue research</summary>

1. Compare what the run promised with what actually finished. Check proof scope, executable tests, baseline coverage, reproduction, timing receipts and publication status where applicable. Fix in-scope gaps that can be resolved now. Record pending work, dependencies and outstanding verification without treating them as completed.
   For any new language release, include the independent packaging audit and the verified public asset digest in the closeout. [Release audit requirements](sorting/exact-slot-sort/python/release/#independent-packaging-audit)
2. Research the strongest new or changed leads. Read original papers, upstream implementations and workload documentation. Check for prior art, a stronger comparator, usable public inputs and a falsifiable performance opportunity. Reassess the leading ready candidates and credible refinements using that evidence. Add qualified proposals, update ratings or record why the order still stands.
3. Record the dated closeout, source links, the reason for any rating changes and remaining work. Regenerate the ranked display, run its check and verify the next selection. Publish the audit with the run or link it from the affected study and ledger. [Research closeout records](prioritization/research-queue/audits/)

</details>

### Daily housekeeping

Once per Chicago calendar day, spend up to ten minutes on one rotating check after the experiment. Run `python3 prioritization/research-queue/python/housekeeping.py --due` and log the date, check, evidence and outcome. Queue larger improvements and preserve published version pins. [Housekeeping ledger](prioritization/research-queue/housekeeping.json)

## Completed studies

**Catalog reassessment.** The strict-win rule leaves all three release scopes intact. A Ruby-only Peak Pair result passed its narrower comparison, and the wider native-control comparison still failed. A checked Java Anchor arithmetic change also missed its development gate. [Audit, proof checks and raw replay](prioritization/research-queue/audits/2026-11-29-catalog-review.md)

**Checked Rank Raster C++ follow-up.** A same-contract adaptation of the experimental rank-repair variant tied the released code on fresh yellow-taxi dates and missed the release rule. [Raw measurements and replay](intervals/rank-raster-profile/python/benchmarks/native/validated-repair/) · [Closeout and queue review](prioritization/research-queue/audits/2026-11-29-release-and-rank-raster-review.md)

**C# Exact Slot Sort** won 11 of 12 constructed comparisons and 0 of 72 public comparisons, including repeat runs on the same inputs. It remains research only. [C# results and controls](sorting/exact-slot-sort/csharp/benchmarks/README.md) · [Stable-merge transfer](intervals/rank-raster-profile/python/benchmarks/stable-merge-transfer/) · [Algorithm catalog](README.md)

<a name="bracket-count"></a>

### Bracket Count · sets · Python

Bracket Count took 54–60% more time than the fastest control on the median pair and lost all eight groups in both workers. Four-lane NEON was most often fastest. [Frozen measurements and replay](https://github.com/xdlbx/algorithms/tree/7fc156bf287f2bb5a3e464c5a87c5e0e3ef17cd0/sets/bracket-count/python/benchmarks/discovery)

<details>
<summary>Original question, protocol and selection history</summary>

**In practice.** A catalog showing the count next to “blue” after a shopper selects “in stock” needs the exact overlap of two sets of product IDs. The census posting lists in this study provide recorded index data for testing that operation.

**Measured result.** The two workers took 1.5391× and 1.5970× the fastest control’s time on the median pair, winning 9 and 10 of 199 pairs respectively. Only two pairs triggered the density certificate, both on singleton ranges. The independent replay checked all 199 expected counts and 14,328 scheduled batches.

**API and hypothesis.** Count common values in two sorted, duplicate-free, contiguous native-endian uint32 buffers. A search service doing a one-off filter intersection can use its posting lists directly. Clip their common value range, use ranks and endpoints to certify an uninterrupted run, then fall back to merge or galloping search. Roaring and SIMD intersections already exploit local structure. The question is whether this extra run check repays its cost on actual unpacked lists. [CRoaring paper](https://arxiv.org/abs/1709.07821) · [SIMD intersection implementations](https://github.com/lemire/SIMDCompressionAndIntersection)

**Decision and cost.** The frozen discovery uses 199 numerically adjacent posting-list pairs from `census-income.zip`, partitioned into eight groups. The two fresh workers compare ten one-shot controls, including matched native variants, sets, NumPy and PyRoaring. Count construction inside the call for each control that needs it. Separately report already-built PyRoaring for repeat queries. Discovery closed this version. The independent workers missed all eight groups, so `weather_sept_85.zip` remains sealed. Repeated-query performance and other integer types require separate evidence. Budget about three hours for discovery. [Frozen discovery protocol](https://github.com/xdlbx/algorithms/blob/1989927694299165f38351425a354a0cd2bcfe0e/sets/bracket-count/python/benchmarks/discovery/PLAN.md) · [Public index datasets](https://github.com/RoaringBitmap/real-roaring-datasets) · [PyRoaring cardinality API](https://pyroaringbitmap.readthedocs.io/en/latest/)

</details>

<a name="road-frontier-tiles"></a>

### Complete distances on road networks · graphs · C++

Road Frontier Tiles took 35.9–37.5% more time on the Pennsylvania graph and lost at all eight starting junctions in both workers. The ordinary level frontier led 13 of 16 comparisons and FIFO led three. [Raw measurements and controls](graphs/road-frontier-tiles/cpp/discovery/)

<details>
<summary>Original question, protocol and selection history</summary>

**In practice.** A map editor can check the two-segment neighborhood of a junction and identify disconnected parts of a road extract from a single array of hop counts. A junction reached through one intermediate junction has distance two. Estimating driving time would require weights for the road segments.

Sorting the frontier and testing GAPBS and LAGraph controls also failed to rescue the tiling hypothesis. The California graph remains available for an independently justified future test.

**API and hypothesis.** `distances(csr, source)` returns the unweighted hop count for every vertex, with −1 for unreachable vertices. On a sparse road graph, collect each level's frontier in small vertex-ID tiles and visit only touched tiles to improve adjacency and distance-array locality. Set distances when a vertex is first enqueued. A simple queue and direction-optimizing traversal already avoid substantial work. Include both, a per-level frontier sort, the same traversal without tiles and SuiteSparse/LAGraph level-only BFS. For GAPBS, time a distance-producing adaptation as well as the public parent-producing kernel with its full result conversion. [GAP Benchmark Suite](https://github.com/sbeamer/gapbs) · [LAGraph breadth-first search](https://github.com/GraphBLAS/LAGraph)

**Decision and cost.** Use all edges of Stanford SNAP's Pennsylvania road graph for discovery and California for confirmation. Symmetrize and deduplicate consistently. Retain original vertex-ID order. Pick eight roots per graph at the midpoints of eight equal-count strata of sorted nonisolated IDs. Use a simple FIFO oracle to verify every output distance. The primary is a repeated-root, single-thread query from each library's prepared representation. Report construction time, graph and workspace bytes, and each implementation's default parallel run separately. Freeze the tile width before discovery. Apply the 10% gate across all eight roots in each arm. Small frontiers and poorly localized IDs can make extra bookkeeping slower. The result would concern hop counts on this road input class. These SNAP inputs are outside the official GAP scoring suite. Estimate one to two cycles. [Pennsylvania road network](https://snap.stanford.edu/data/roadNet-PA.html) · [California road network](https://snap.stanford.edu/data/roadNet-CA.html)

On November 28, 2026, the first expanded ranking selected **Road Frontier Tiles**. It tied sparse compressed-log reads at 10 points. A smaller estimated discovery effort broke the tie. The graph experiment starts with Pennsylvania road junctions and reserves California for independent confirmation. The selection log initially transposed the state names. It was corrected to match the original queue entry before either graph was opened. [Correction and timestamp](https://github.com/xdlbx/algorithms/commit/cdb1e5a280744599dc778de08518fbff2b950038) [Pennsylvania workload](https://snap.stanford.edu/data/roadNet-PA.html) · [GAP Benchmark Suite](https://github.com/sbeamer/gapbs) · [Published test plan](https://github.com/xdlbx/algorithms/blob/9fb8faccb9f647139a474d31fc712a1df094dd74/graphs/road-frontier-tiles/cpp/discovery/PLAN.md)

</details>

<a name="indexed-log-windows"></a>

### Sparse reads of compressed logs · compression · Ruby

An alert points to line 80,000 of an archived job log. To see what led to the failure, the on-call engineer needs lines 79,969–80,000 in order, with their original line endings.

**Closed at discovery.** Line Seek took 2.25–2.26× the median paired time of the fastest eligible controls and exceeded the storage limit on all eight HDFS fixtures. [Study and faster controls](compression/line-seek/)

<details>
<summary>Inputs, controls and decision rule</summary>

**API and hypothesis.** `read_lines(archive, first, count)` returns the exact source bytes of that run of lines, including original delimiters. An incident investigator may inspect several short windows in a large archive. Try independently decodable frames that end on a line boundary, with finer row offsets only in frames containing unusually many short lines. Fixed frames, seek tables and blocked gzip are established techniques. The proposed saving is fewer bytes decoded per sparse row query within the same storage budget. [Seekable Zstandard](https://github.com/facebook/zstd/tree/dev/contrib/seekable_format) · [BGZF and its index](https://www.htslib.org/doc/bgzip.html)

**Decision and cost.** Use Loghub HDFS v1 for discovery and Blue Gene/L for confirmation. Take the first eight consecutive blocks of 32,768 lines per source. Freeze 64 deterministic random starts and range lengths of 1 and 32 before timing. Compare multiple frame sizes of seekable Zstandard, BGZF with a row index, and a fixed-frame version of the candidate with the same Ruby binding. A plain file with a newline index is an additional speed and space reference. Charge every index byte against a predeclared cap of 110% of single-frame Zstandard level 3. Measure archive construction and separately time opening plus a full query batch and querying an open archive. Apply the 10% gate to the predeclared open-archive batch against the fastest fitting rival. Report full sizes and build times, including alternatives outside the cap. A win applies to repeated sparse reads on a warm local archive. Estimate two cycles for the adapters and both datasets. [Loghub corpus, access terms and original downloads](https://github.com/logpai/loghub)

</details>

<a name="asof-clock-repair"></a>

### Time alignment of station measurements · searching · Python

A station issued condition reports at 10:00 and 11:00. An analyst pairs a 10:45 wind sample with the 10:00 report. For a 12:05 sample, both reports are older than the one-hour limit, so the match is empty.

**Closed at discovery.** Grouped Clock Repair improved on the pointwise predictor and lost every month to compiled merge controls. [Study](searching/clock-repair/) · [Closeout and queue research](prioritization/research-queue/audits/2026-11-28-clock-repair.md)

<details>
<summary>Inputs, controls and decision rule</summary>

**API and hypothesis.** `asof_indices(observed, queries, tolerance)` takes two sorted int64 time arrays and returns the last source index at or before each query within tolerance, or −1. Predict the index from the station clock, verify its two neighboring timestamps, and repair a miss with a bounded search followed by ordinary search. A straight sorted merge also needs only one forward pass. Compare against it, NumPy searchsorted, pandas merge_asof and Polars join_asof. Include packing, conversions and allocation of the complete answer from identical array inputs. [NumPy searchsorted](https://numpy.org/doc/stable/reference/generated/numpy.searchsorted.html) · [pandas merge_asof](https://pandas.pydata.org/docs/reference/api/pandas.merge_asof.html) · [Polars join_asof](https://docs.pola.rs/api/python/stable/reference/dataframe/api/polars.DataFrame.join_asof.html)

**Decision and cost.** Match continuous-wind timestamps to the latest standard observation, per station and calendar month, with a one-hour tolerance. Use January through August 2023 at BUZM3 for discovery and January through August 2024 at DESW1 for confirmation. Preserve duplicate timestamps and use the last matching row. Check every answer against a scalar upper-bound search. Gaps, duplicate runs and clock changes can defeat prediction. Apply the 10% gate per station-year. Budget one cycle. [NOAA historical observations](https://www.ndbc.noaa.gov/historical_data.shtml) · [BUZM3 wind](https://www.ndbc.noaa.gov/data/historical/cwind/buzm3c2023.txt.gz) · [BUZM3 standard](https://www.ndbc.noaa.gov/data/historical/stdmet/buzm3h2023.txt.gz) · [DESW1 wind](https://www.ndbc.noaa.gov/data/historical/cwind/desw1c2024.txt.gz) · [DESW1 standard](https://www.ndbc.noaa.gov/data/historical/stdmet/desw1h2024.txt.gz)

</details>

<a name="capped-exact-quantiles"></a>

### Exact quantiles of pageview counts · selection · Python

An analyst wants to know how many views a typical Wikipedia page received in one hour. For five observed pages with 1, 1, 2, 4 and 20 views, the proposed percentile rule gives a median of 2 and a 90th percentile of 4.

**Python v0.1.0 released.** The final installed package retained a 16.4% median saving on Apple M1 Pro. All six native consumer tests and the signed-out archive checks passed. [Release](https://github.com/xdlbx/algorithms/releases/tag/cap-and-select-python-v0.1.0) · [Study](selection/cap-and-select/) · [Run closeout](prioritization/research-queue/audits/2026-11-29-cap-and-select-release.md)

<details>
<summary>Inputs, controls and decision rule</summary>

**API and hypothesis.** `select_counts(values, ranks)` returns exact unsigned counts at four zero-based order-statistic ranks without modifying the input. Use ranks ⌊p(n−1)⌋ at p = 0.5, 0.9, 0.99 and 0.999. Count small values in a fixed histogram with one overflow bin. Read or partition the tail only for unresolved ranks. Histogram selection and partition are established. The proposal relies on the requested ranks falling below the cap often enough to avoid extra work. [NumPy multi-rank partition](https://numpy.org/doc/stable/reference/generated/numpy.partition.html) · [NumPy bincount](https://numpy.org/doc/stable/reference/generated/numpy.bincount.html)

**Decision and cost.** Take all English Wikipedia desktop rows, project code `en`, at 00:00 UTC on days 1–8 of January 2025 and July 2025, one independent hourly file per group. Use January for discovery. Preserve every observed page row and compare all four values to a full numeric sort. Freeze the cap before timing. Include multi-rank partition, full sort, fitted bincount when memory permits and a compiled capped-histogram control with scalar tail selection. Enforce the same memory ceiling and report peak bytes. Record tail-heavy counterexamples. A pass under the 10% rule covers observed pages and these specified ranks. Budget one cycle after extraction. [Wikimedia definition and CC0 terms](https://dumps.wikimedia.org/other/pageviews/readme.html) · [January files](https://dumps.wikimedia.org/other/pageviews/2025/2025-01/) · [July files](https://dumps.wikimedia.org/other/pageviews/2025/2025-07/)

</details>
