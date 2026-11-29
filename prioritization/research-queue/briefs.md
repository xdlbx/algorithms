# Research experiment briefs

[Back to the ranked research queue](../../RESEARCH_QUEUE.md). Each proposal describes an unmeasured experiment.

<a name="dictionary-count"></a>

### Count accepted values in an encoded column · aggregation · Python

In a dictionary column `[cash, null, card, cash]`, accepting `cash` returns 2. Compare a validity-aware block counter that dispatches on accepted code density with PyArrow `is_in` plus `sum`, DuckDB `count` with a filter, and scalar and vectorized fused lookup-table loops. Use January 2024 yellow-taxi payment codes for discovery and July 2024 green-taxi codes for confirmation. Create dictionary arrays explicitly from the published payment codes. Report both the prepared-column call and raw-source time against rivals free to use integer codes directly, including encoding, validity handling and setup. Stop if block dispatch loses to the fastest fixed loop in any preregistered selectivity group. [NYC trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [Arrow membership](https://arrow.apache.org/docs/python/generated/pyarrow.compute.is_in.html)

<a name="run-boundary-changes"></a>

### Count state changes in a nullable event column · aggregation · Rust

`[A,A,null,null,A]` has two changes when null equals null. Count adjacent unequal fixed-width codes using wide comparisons and skip all-equal blocks, carrying the last state across chunks. Compare Arrow run-end encoding followed by run count, shifted vector comparison and a fused native popcount loop, all with identical null semantics. Use January 2023 green-taxi and July 2024 yellow-taxi `payment_type` ordered as published. Charge packed validity reads and chunk boundaries. Stop if the equal-block shortcut loses to unconditional comparisons in any declared group. [NYC trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [Arrow run ends](https://arrow.apache.org/docs/python/generated/pyarrow.compute.run_end_encode.html)

<a name="probe-run-lower-bounds"></a>

### Locate batches of clustered ordered keys · searching · C++

Keys `[1,3,3,9]` and probes `[3,7,1]` yield ranks `[1,3,0]`. Detect stretches of increasing queries and switch between local gallop and an index search after resets. Compare independent `lower_bound`, branchless search, sort–merge–scatter, PGM and RadixSpline with exact duplicate correction. Use SOSD books for discovery and OSM cell IDs for confirmation, using the benchmark's generated lookup order plus preregistered sorted and shuffled stress orders. Return all ranks in original order. Charge detection, index build or equal amortization, duplicate correction and output. Stop if locality appears only after artificial reordering. [SOSD benchmark](https://github.com/learnedsystems/SOSD) · [PGM index](https://pgm.di.unipi.it/) · [RadixSpline](https://github.com/learnedsystems/RadixSpline) · [SOSD dataset checksums](https://github.com/learnedsystems/SOSD/blob/master/scripts/download.sh)

<a name="grapheme-prefix-budget"></a>

### Find the longest grapheme-safe UTF-8 prefix · text · Ruby

For `a` plus combining acute plus `b`, a two-byte budget returns byte offset 0. Scan an ASCII prefix, handling CRLF, and delegate contextual boundaries to a stateful Unicode segmenter. Compare ICU BreakIterator on UTF-8 UText, early-stopping Ruby `each_grapheme_cluster`, and a scalar UAX #29 iterator at matching Unicode versions. Use `# text` sentences in Universal Dependencies English EWT and French GSD release r2.15 on separate discovery/confirmation runs, plus official conformance tests and emoji stress. Charge cursor creation, scans and any transcoding. Stop on a boundary mismatch or a loss to ICU in a declared budget group. [Unicode text segmentation](https://www.unicode.org/reports/tr29/) · [ICU boundary analysis](https://unicode-org.github.io/icu/userguide/boundaryanalysis/) · [UD English EWT](https://github.com/UniversalDependencies/UD_English-EWT) · [UD French GSD](https://github.com/UniversalDependencies/UD_French-GSD) · [Unicode conformance tests](https://www.unicode.org/Public/17.0.0/ucd/auxiliary/GraphemeBreakTest.txt)

<a name="editor-column-batch"></a>

### Translate batches of UTF-8 editor columns to UTF-16 · text · Rust

On the line `a😀z`, valid byte columns `[0,1,5,6]` map to `[0,1,3,4]`. Build per-block correction counts and scan only partial blocks for valid code-point boundaries. Compare rust-analyzer’s line index, UTF-16 transcoding with a map, a one-pass sorted-query cursor and simdutf-backed counting. Index and validate the same UTF-8 files for every method, report build time and retained bytes, and charge sorting if needed. Use TypeScript v5.6.3 source for discovery and Ruby v3_3_0 source for confirmation, with ASCII and non-ASCII lines reported separately. Stop if a plain line cursor wins a target group. [LSP position encoding](https://microsoft.github.io/language-server-protocol/specifications/lsp/3.17/specification/) · [rust-analyzer line index](https://github.com/rust-lang/rust-analyzer) · [TypeScript source](https://github.com/microsoft/TypeScript) · [Ruby source](https://github.com/ruby/ruby)

<a name="decimal-batch-parse"></a>

### Parse same-scale decimal runs to binary64 · parsing · C++

`[1.25,-0.0,1e2]` must produce binary64 1.25, negative zero and 100, bit for bit. Classify batches by digit widths and shared decimal scale, use certified exact integer paths and fall back on ambiguous rounding. Compare fast_float per token, `std::from_chars` and the same scanner with the batch path disabled. Use float-data `canada.txt` for discovery and `noaa_global_hourly_2023.txt` for confirmation, parsing both as binary64. Include its synthetic hard-decimal corpus in correctness checks against MPFR. Charge classification, fallback, delimiters and writes. Stop on any rounding discrepancy or if fallback erases the gain. [Decimal benchmark corpus](https://github.com/fastfloat/float-data) · [fast_float](https://github.com/fastfloat/fast_float)

<a name="weather-observation-gaps"></a>

### Find the longest run of missing observation dates · time-series · Python

Between inclusive days 1 and 8, observations on `[2,3,7]` leave days 4–6 as the earliest longest gap. Return start and length, including leading and trailing gaps, with empty result for full coverage. Compare per-month bit masks and a cross-month summary with NumPy differences, DuckDB `lead`, and a fused loop over sorted dates. Freeze GHCN-Daily PRCP records by station, using 2019 for discovery and 2023 for confirmation, with year endpoints and leap-day controls. Charge mask construction and grouping equally. Stop if dense representation loses in any density band. [GHCN-Daily annual records](https://www.ncei.noaa.gov/pub/data/ghcn/daily/by_year/) · [NumPy differences](https://numpy.org/doc/stable/reference/generated/numpy.diff.html) · [DuckDB window functions](https://duckdb.org/docs/stable/sql/functions/window_functions)

<a name="trailing-window-max"></a>

### Compute repeated trailing maxima in daily series · time-series · C++

For `[2,5,5,1]` and width 2, return `[5,5,5]`. Test a plateau-aware block scan that reuses equal prefix/suffix maxima, against a monotone deque, van Herk/Gil-Werman block maxima and SciPy `maximum_filter1d` cropped to complete windows. Use station-grouped GHCN-Daily TMAX in 2018 and 2022, splitting at missing calendar days. Charge full output, workspace and equal preprocessing. Include flat, oscillating and extreme values. Stop if the shortcut only helps artificially constant runs or loses a preregistered window size. [GHCN-Daily annual records](https://www.ncei.noaa.gov/pub/data/ghcn/daily/by_year/) · [SciPy maximum_filter1d](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.maximum_filter1d.html)

<a name="bitmap-window-counts"></a>

### Count set members in batches of numeric windows · sets · C++

For set `{1,2,6,8}`, windows `[1,3)` and `[5,8)` return `[2,1]`. Split endpoints by container and reuse rank state across ranges. Compare CRoaring range cardinality and batched rank differences, plus binary search on packed IDs and an offline sorted endpoint sweep. Use the public `census-income` and `weather_sept_85` sets, deriving neighboring and scattered endpoints deterministically from separate member lists. Preserve original query order. Charge endpoint sorting, representation build or equal reuse, and output. Stop if an ordinary sorted rank sweep wins any declared query order. [CRoaring API](https://github.com/RoaringBitmap/CRoaring/blob/master/include/roaring/roaring.h) · [Real Roaring datasets](https://github.com/RoaringBitmap/real-roaring-datasets)

<a name="triple-facet-cardinality"></a>

### Count three simultaneous bitmap filters · sets · C++

For `{1,3,7}`, `{3,7,8}` and `{0,7}`, return 1. Predict the cheapest pair independently within each container, then count the third filter without materializing an intermediate bitmap. Compare CRoaring pair-AND followed by `and_cardinality` in every order, a smallest-set membership scan and fused three-way native word-popcount and sorted-ID loops. Use fixed distinct list triples in `census1881` and `weather_sept_85`, stratified before timing by density and skew. Charge all container probing, conversion and temporaries. Stop if the fixed fused kernels match or beat selection in any group. [CRoaring API](https://github.com/RoaringBitmap/CRoaring/blob/master/include/roaring/roaring.h) · [Real Roaring datasets](https://github.com/RoaringBitmap/real-roaring-datasets)

<a name="compressed-posting-seek"></a>

### Find successor IDs in delta-compressed postings · compression · C++

List `[2,7,13]` and targets `[1,7,10,20]` yield `[2,7,13,none]`. Add a bounded sub-block restart directory to delta-coded IDs and choose skip or continued decode from target distance. Compare Stream VByte and FastPFOR with standard block maxima and restart, CRoaring's equal-or-larger iterator, and plain sorted IDs. Use `census1881` and `wikileaks-noquotes` postings with targets derived from sibling lists. Include directory construction, bytes per ID and sequential and sparse walks. Stop if access speed requires exceeding the preregistered storage cap or fixed checkpoints win a target group. [Real Roaring datasets](https://github.com/RoaringBitmap/real-roaring-datasets) · [Stream VByte](https://github.com/lemire/streamvbyte) · [FastPFOR](https://github.com/fast-pack/FastPFOR) · [CRoaring API](https://github.com/RoaringBitmap/CRoaring/blob/master/include/roaring/roaring.h)

<a name="mask-window-area"></a>

### Count foreground pixels inside an annotation crop · imaging · Python

In a two-row mask `[[1,0,1],[1,1,0]]`, the last two columns contain two foreground pixels. Traverse COCO’s column-major RLE with run-end checkpoints and skip complete columns outside a half-open rectangle. Compare pycocotools decode-and-slice, crop-mask intersection plus `area`, and direct native run overlap without the index. Freeze crowd RLEs in COCO train2017 for discovery and disjoint val2017 images for confirmation. Normalize each source segmentation into the same RLE, charging any conversion. Include first-call decoding, index bytes and repeated-query break-even. Stop if direct run intersection wins a declared sparse or dense crop group. [COCO annotations](https://cocodataset.org/#download) · [COCO mask library](https://github.com/cocodataset/cocoapi/blob/master/common/maskApi.c)

<a name="polygon-cell-covers"></a>

### Classify point batches against prepared map boundaries · geometry · Python

A square with corners `(0,0)` and `(4,4)` covers `(0,2)` and excludes `(5,2)`. For fixed valid planar polygons, certify each occupied grid cell as wholly covered, disjoint or unresolved, then send unresolved points to GEOS. Return all matching polygon IDs, including overlaps and holes. Compare prepared GEOS plus STRtree, Shapely vectorized queries and a cell cache without certification. Use Natural Earth 1:10m populated places and admin boundaries in Europe and South America as separate cohorts. Freeze the projection and charge tile construction, retained bytes and boundary fallbacks. Stop on any boundary mismatch or if index construction erases the claimed reuse advantage. [Natural Earth cultural vectors](https://github.com/nvkelso/natural-earth-vector/tree/master/10m_cultural) · [GEOS C API](https://libgeos.org/usage/c_api/) · [Shapely prepared predicates](https://shapely.readthedocs.io/en/stable/reference/shapely.prepare.html) · [Shapely STRtree](https://shapely.readthedocs.io/en/stable/strtree.html)

<a name="neighbor-cell-batches"></a>

### Find exact nearest map features for clustered requests · geometry · Python

For sites `(0,0,id=2)` and `(2,0,id=1)`, query `(1,0)` returns ID 1 under the smallest-ID tie rule. Try proving one nearest site for every query in a tile using distance bounds, then fall back to exact search. Compare cKDTree with exact tie repair, GEOS STRtree nearest plus ties, and a native uniform grid. Use Natural Earth 1:10m airports as sites and populated places as queries in North America and Asia, in integer projected metres. Bound coordinate magnitude and square in wide integers. Charge index builds, tile tests and tie repair. Stop if certification overhead outweighs reuse in a declared density group. [Natural Earth cultural vectors](https://github.com/nvkelso/natural-earth-vector/tree/master/10m_cultural) · [SciPy cKDTree](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.cKDTree.query.html) · [Shapely STRtree](https://shapely.readthedocs.io/en/stable/strtree.html)

<a name="triangle-prefix-reuse"></a>

### Reuse shared adjacency prefixes when counting triangles · graphs · C++

A triangle with one attached leaf has count 1. Orient each edge by degree then ID, detect adjacent identical forward-list prefixes and reuse their contribution only when the intersected counterpart also matches. Compare GAPBS triangle counting, LAGraph masked triangle counting, and the same oriented native intersection with reuse disabled. Use SNAP ca-GrQc and ca-HepTh as separate graphs, deduplicate edges and remove loops for all methods. Charge preprocessing, signatures, collision verification and memory. Stop before confirmation if exact reusable pairs are too rare for their maximum possible savings to repay the detection pass. [SNAP general relativity collaborations](https://snap.stanford.edu/data/ca-GrQc.html) · [SNAP high energy collaborations](https://snap.stanford.edu/data/ca-HepTh.html) · [GAP Benchmark Suite](https://github.com/sbeamer/gapbs) · [LAGraph](https://github.com/GraphBLAS/LAGraph)

<a name="core-bucket-peeling"></a>

### Reduce repeated bucket updates during exact core peeling · graphs · C++

In a triangle with a leaf, triangle vertices have core number 2 and the leaf has 1. Batch updates to common high-degree neighbors within a peel level, requeuing newly eligible vertices until the level is exhausted. Compare igraph coreness, LAGraph all-core decomposition where available, and Batagelj–Zaveršnik bucket peeling in the same representation. Use SNAP ca-GrQc and ca-HepTh separately, deduplicated as undirected simple graphs, checking isolates and simultaneous cascades on small oracles. Charge edge normalization equally, buffers and propagation. Stop if a straightforward bucket pass is fastest on any target graph group. [SNAP general relativity collaborations](https://snap.stanford.edu/data/ca-GrQc.html) · [SNAP high energy collaborations](https://snap.stanford.edu/data/ca-HepTh.html) · [igraph coreness](https://igraph.org/c/html/latest/igraph-Structural.html#igraph_coreness) · [LAGraph](https://github.com/GraphBLAS/LAGraph)

<a name="sparse-active-rows"></a>

### Find graph vertices with at least k active neighbors · sparse-matrices · Python

For rows with neighbor sets `{1,3}` and `{2,3}`, active columns `{1,3}` and threshold 2 return only row 0. Use per-block degree bounds to switch between column-driven saturating counts and row scans with early termination. Compare SciPy CSR integer matrix–vector multiply, SuiteSparse GraphBLAS sparse-vector products, and direct native row-scan and column-accumulate implementations. Use SuiteSparse California and Pennsylvania road graphs, with seeded single-region and scattered column sets in fixed density bands. Charge switches, marks, resets and sorted output. Stop if neither side of the switch clears the fastest fixed control in all target groups. [SuiteSparse California road graph](https://sparse.tamu.edu/SNAP/roadNet-CA) · [SuiteSparse Pennsylvania road graph](https://sparse.tamu.edu/SNAP/roadNet-PA) · [SciPy sparse arrays](https://docs.scipy.org/doc/scipy/reference/sparse.html) · [SuiteSparse GraphBLAS](https://github.com/DrTimothyAldenDavis/GraphBLAS)

<a name="temporal-edge-coalesce"></a>

### Count repeated graph edges in an exact sparse snapshot · sparse-matrices · Python

Observed directed edges `(1,2),(2,1),(1,2)` yield sorted triples `(1,2,2),(2,1,1)`. Try small per-source accumulators that flush only on capacity, then merge sorted residuals. Compare SciPy COO `sum_duplicates`, SuiteSparse GraphBLAS build with integer addition, a hash-aggregate-and-sort control and native radix sort followed by run reduction. Use SNAP Stack Overflow interactions and Wiki-Talk temporal events separately in their published time order. Freeze window lengths and wide integer counts, charging extraction equally and all sorting, buffers and output. Stop if random-source windows defeat the localized aggregation. [SNAP Stack Overflow interactions](https://snap.stanford.edu/data/sx-stackoverflow.html) · [SNAP Wiki-Talk temporal network](https://snap.stanford.edu/data/wiki-talk-temporal.html) · [SciPy COO duplicate reduction](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.coo_matrix.sum_duplicates.html) · [SuiteSparse GraphBLAS](https://github.com/DrTimothyAldenDavis/GraphBLAS)

<a name="bounded-rating-top-k"></a>

### Return the most highly rated items per viewer · selection · Python

For `(movie,stars)=[(9,5),(2,5),(3,4)]`, top two returns `[2,9]`, ordered by descending stars then ascending ID. Keep small bounded candidate lists only for score bins that can still contribute. Compare DuckDB grouped top-N with encoded deterministic tie order, grouped sort-and-head, a fixed heap and per-score-bin native selection. Use MovieLens 1M for discovery and 20M ratings dated after the latest 1M timestamp for confirmation, avoiding overlapping events without assuming identical user IDs. Charge group creation, ID ties and ordered output. Stop if the fastest fixed bounded-bin control matches dispatch in a declared k group. [MovieLens datasets](https://files.grouplens.org/datasets/movielens/) · [DuckDB grouped top N](https://duckdb.org/2024/10/25/topn)

<a name="document-pattern-presence"></a>

### Report which literal patterns occur in each file · text · Rust

Patterns `he`, `she`, `z` in `shehe` return IDs `{0,1}`. Try retiring fully matched pattern groups at block boundaries while continuing boundary-spanning matches. Compare Aho–Corasick overlapping search plus per-file bits, independent per-pattern `memmem`, and a grouped automaton without retirement. Freeze ASCII diagnostic literals and file-size strata before reading Ruby v3_3_0 discovery and CPython v3.12.0 confirmation source trees. Charge automaton construction or equal reuse, retirement bookkeeping, and ordered IDs. Stop on missed overlaps or if retirement wins only for duplicated synthetic strings. [Rust Aho–Corasick](https://github.com/BurntSushi/aho-corasick) · [Ruby source](https://github.com/ruby/ruby) · [CPython source](https://github.com/python/cpython)

<a name="name-cutoff-search"></a>

### Retrieve all place names within a fixed edit radius · text · Python

With entries `Bath, Bat, Bay` and query `Bats`, radius 1 returns `Bath, Bat` in input order under unit-cost Unicode code-point Levenshtein distance. Test length-bucketed character-block lower bounds before exact verification. Compare RapidFuzz cutoff scans, a trie with Levenshtein state and delete-neighborhood lookup with exact verification for radii 1–2. Use Natural Earth European and Asian populated-place names separately, with nonempty English display names as queries against local primary names, plus predeclared typos and empty/short/same-name controls. Fix normalization, include index building and bytes, and verify all IDs. Stop if filtering fails to beat the best exact control for either radius. [Natural Earth cultural vectors](https://github.com/nvkelso/natural-earth-vector/tree/master/10m_cultural) · [RapidFuzz](https://github.com/rapidfuzz/RapidFuzz) · [Lucene Levenshtein automata](https://lucene.apache.org/core/9_12_1/core/org/apache/lucene/util/automaton/LevenshteinAutomata.html)

<a name="minimal-line-edit-count"></a>

### Compute the minimum line insertions and deletions across revisions · text · Rust

`[a,b,a]` to `[a,a]` costs one deletion. Split only at anchors with a proven shortest-path certificate, otherwise fall back to exact Myers. Compare full Myers with prefix/suffix trimming, a bit-parallel LCS distance, and Git `--minimal` as an additional tool-level control, checking every output against an independent exact oracle. Use changed text-file pairs in tagged Ruby v3_2_0→v3_3_0 and CPython v3.11.0→v3.12.0 source trees. Charge splitting, byte equality after hash hits and process costs separately. Stop on an anchor counterexample or if certification costs more than the saved search. [Git minimal diff](https://git-scm.com/docs/git-diff) · [Git xdiff](https://github.com/git/git/tree/master/xdiff) · [Ruby source](https://github.com/ruby/ruby) · [CPython source](https://github.com/python/cpython)

<a name="overtaking-departures"></a>

### Find the earliest direct arrival after a departure deadline · searching · Rust

Direct trips `(depart,arrive)=[(5,20),(8,15)]` give earliest arrival 15 at deadline 5. Store only departure breakpoints where the suffix minimum changes, with a dense fallback per stop pair. Compare plain binary search on suffix minima, reverse offline sweep, DuckDB reverse ASOF over the same suffix table and exact direct-trip enumeration. Use complete MBTA GTFS snapshots for two nonoverlapping service weeks in January and September 2024, including times after 24:00, calendar exceptions and downstream stop order. Charge schedule expansion or equal amortization, breakpoint construction and all query sorting. Stop if fixed suffix search wins any declared query-density group. [GTFS schedule specification](https://gtfs.org/documentation/schedule/reference/) · [MBTA archived feeds](https://cdn.mbta.com/archive/archived_feeds.txt) · [DuckDB ASOF join](https://duckdb.org/2025/02/19/asof-plans)

<a name="bounded-csv-count"></a>

### Count matching field values in quoted CSV records · parsing · Ruby

In `id,tag` records `1,"a,b"` and `2,a`, exact equality with `a` counts 1. Track delimiter/quote parity by block and verify only the selected field on candidate rows. Compare Ruby CSV iteration, Arrow streaming CSV projection, DuckDB single-thread CSV projection plus count and a native finite-state scanner. Use decompressed 2019 and 2023 GHCN-Daily by-year files with explicit headerless schema for element codes and quoted ancillary-field variants for correctness. Freeze encoding, quote escaping and embedded-newline behavior. Charge full scan, verification and runtime crossings. Stop if sampling finds no useful field-skipping or the direct scanner wins a declared target. [GHCN-Daily annual records](https://www.ncei.noaa.gov/pub/data/ghcn/daily/by_year/) · [Ruby CSV](https://github.com/ruby/csv) · [Arrow CSV](https://arrow.apache.org/docs/python/csv.html) · [DuckDB CSV reader](https://duckdb.org/docs/stable/data/csv/overview)
