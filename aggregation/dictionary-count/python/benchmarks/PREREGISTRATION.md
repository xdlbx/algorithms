# Dictionary Count discovery protocol

Frozen before timing. A payments analyst counts trips with any accepted payment code. For the values `[2, null, 1, 2]` and accepted codes `{2}`, the count is two. The algorithm tests membership once per dictionary entry, then selects a counting loop by the number of accepting or rejecting entries. This is a study of a fused implementation of established dictionary filtering.

| Boundary | Timed input and result |
|---|---|
| Prepared | One valid CPU Arrow dictionary array with signed 32-bit indices and signed 64-bit integer dictionary values, plus a Python tuple of signed 64-bit integer payment codes. Return one Python integer. Count every matching valid row once. Exclude null indices and null dictionary entries. Duplicated dictionary values and requested values are legal. |
| Raw | The same logical rows as one nullable Arrow int64 array, plus the same tuple. The candidate builds the dictionary inside each timed call. Incumbents can work directly on the integer values. Data-file I/O and import/build are outside both boundaries. |

Use TLC January 2024 yellow trips for discovery. Pin the original Parquet files by SHA-256. The confirmation file was streamed only for its digest, before any column extraction.

| Phase | Original Parquet file | SHA-256 |
|---|---|---|
| Discovery | [January 2024 yellow](https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet) | `c4d59da7bbc8abaeeeb1727947ee93d9891a71acb42854bd80db1571b2030510` |
| Confirmation | [July 2024 green](https://d37ci6vzurychx.cloudfront.net/trip-data/green_tripdata_2024-07.parquet) | `ce0d7591316050bea21da49e383eb733411e98ae17e114afcc7fbe4b36b116f2` |

Read `payment_type` in Parquet file order, with no sorting or sampling by outcome. Use three disjoint slices of length min(65,536, floor(N/3)), at offsets 0, floor((N−length)/2), and N−length. Preserve original nulls. For prepared cells, encode each slice independently with Arrow dictionary_encode. The registered query groups are cash `(2,)`, mixed `(1,3,4)`, and all listed methods except cash `(0,1,3,4,5,6)`. Record the actual counts. Payment codes reflect what providers reported.

Compare the complete adaptive call to (1) a generic fused C scalar validity-aware lookup, (2) a fixed vector table lookup for small dictionaries on ARM64 with scalar fallback, (3) PyArrow is_in(skip_nulls=True) with sum, (4) single-thread DuckDB filtered count from the supplied Arrow array with a reusable connection and fresh relation, and (5) plain Python decoded membership. Raw controls include Arrow, DuckDB, Python and a direct compiled integer scan, free to avoid constructing a dictionary. Also compare a prepared one-sided specialization that may choose only positive singleton equality or the table fallback. Charge creating value sets, table formation and output boxing inside each call. Report process startup separately from the warm timings. No cached per-input dictionary mask, result or DuckDB registration.

Run three fresh serial processes with CPython 3.12.13, PyArrow 26.0.1, DuckDB 2.0.1 and NumPy 2.5.5 on Apple Arm64. Build the native candidate and native controls with the same Apple Clang 17 toolchain and optimization flags. In each process and cell verify all outputs against a separate decoded Python oracle before timing, then warm each method once. Use seven paired rounds with a deterministic shuffle of method order per round. Retain elapsed nanoseconds for single complete calls with perf_counter_ns, clock resolution and runtime/build details. For each worker and group within each boundary, pool its three slices and seven rounds. Divide the candidate time by each control's time for the same pair and report the median; the greatest median ratio is binding. Also report each worker's median ratio per control pooled across the three groups. Every worker and group must beat every applicable control with median elapsed-time saving greater than two clock ticks. A measured loss in any cell blocks the combined release. The prepared and raw results are reported separately.

If discovery passes both boundaries, freeze the same source and rerun on fresh July 2024 green trips with identical slice selection, queries and worker design. Keep confirmation untouched after a discovery loss. Later tuning on inspected data is exploratory and requires new cohorts for promotion. A candidate requires separate runtime/platform, portability and release audits before packaging.

[Arrow columnar representation](https://arrow.apache.org/docs/format/Columnar.html#dictionary-encoded-layout) · [Arrow membership](https://arrow.apache.org/docs/python/generated/pyarrow.compute.is_in.html) · [DuckDB FILTER](https://duckdb.org/docs/stable/sql/query_syntax/filter.html) · [NYC TLC public source](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)
