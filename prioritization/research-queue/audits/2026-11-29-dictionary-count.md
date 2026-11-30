# November 29 research run · Dictionary Count

## Queue review

Public main started at `b410122` with 26 ready studies and no active claim. The same-repository worktrees did not claim this study. Dictionary Count and Editor Column Batch retained score 12 and effort 2. The stable ID tie-break selected Dictionary Count, which was claimed and preregistered in `25d0790`.

- **Dictionary Count.** The TLC publishes the payment field for both taxi types. Arrow's generic set lookup and DuckDB's dictionary execution are serious incumbents. The count-only API can avoid allocating a row mask, but it still has to beat fixed fused loops with the same Arrow inputs. The raw arm checks whether allocating the dictionary consumes the saving. [TLC dataset](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [Arrow set lookup source](https://github.com/apache/arrow/blob/main/cpp/src/arrow/compute/kernels/scalar_set_lookup.cc) · [DuckDB vector formats](https://duckdb.org/docs/1.5/internals/vector)
- **Editor Column Batch.** The language-server protocol's UTF-16 positions give a concrete use case, and rust-analyzer already tracks wide characters in its line index. The proposed batch index must also beat a cursor and a SIMD implementation on the same positions. That remains an independent experiment under the same rating. [LSP position encodings](https://microsoft.github.io/language-server-protocol/specifications/lsp/3.17/specification/) · [rust-analyzer line index](https://rust-lang.github.io/rust-analyzer/line_index/index.html) · [simdutf](https://github.com/simdutf/simdutf)
- **Additional directions.** The FastLanes layout gives good reason to compare against SIMD-friendly adjacent-value scans in the ready state-change study. Its compressed format figures do not answer the exact Arrow count-only API on the same prepared column. ClickBench establishes an independent SQL workload and gives an avenue for future external replication if the count-only mechanism works. Running a query over a whole ClickBench table would use a different timing boundary. Neither source justifies adding a duplicate candidate or changing the ranking. [FastLanes paper](https://www.vldb.org/pvldb/vol16/p2132-afroozeh.pdf) · [ClickBench original suite](https://github.com/ClickHouse/ClickBench)

## Experiment closeout

The run delivered the [Python implementation, Lean model and paper](../../../aggregation/dictionary-count/). The public control amendment was frozen at `6650690` before discovery. The [discovery files](../../../aggregation/dictionary-count/python/benchmarks/discovery/) contain 2,457 complete calls, all three worker receipts and the replayed paired comparisons. The compiled binary and all timed source hashes match the worker records. Six differential test methods passed with PyArrow 26.0.1 on CPython 3.12.13 and PyArrow 21.0.0 on CPython 3.9.6. The fresh queue and study test run passed 33 tests and 88 subtests. The adapter covered 59/59 statements and 12/12 reported branches. The native sanitizer suite passed. The public example returns two matches through the native raw and prepared APIs.

| Boundary | Binding pooled control | Candidate time, by worker | Group checks passed |
|---|---|---:|---:|
| Prepared | Fixed ARM64 vector table | 1.01–1.59× | 1/9 |
| Raw | Direct native integer membership | 7.05–7.10× | 0/9 |

The public slices contained no nulls, and the tail held only code zero. Tests cover null dictionary entries, null indices, masked payloads and buffer offsets independently of the timings. The [refinement record](../../../aggregation/dictionary-count/python/benchmarks/REFINEMENTS.md) distinguishes executable tests, Lean arguments and performance. The discovery results establish a loss on this workload. July confirmation stayed sealed, and only Apple Arm64 has measured evidence. No release, package or platform speed claim was added.

The [exploratory follow-up](../../../aggregation/dictionary-count/python/benchmarks/DIAGNOSTIC.md), frozen at `7b76ce9`, explains why the raw boundary failed. Encoding alone took 91.0–96.8% of the complete raw adaptive call at the paired medians. The one-slot shortcut reduced elapsed time on the constant slice by 68.6–69.0%, with a small loss across the nonconstant slices in both workers. Constant metadata could support a new, narrower question on a different workload where that metadata is already present. A preregistered study would need a fresh mixed-cardinality public input and an incumbent allowed to exploit the same metadata. A different raw mechanism would need to avoid making the dictionary.

## Next selection

Closed Dictionary Count and retained the ratings of the ready studies. The updated ledger has 25 ready studies and no active claim. The rank generator and display check select **Editor Column Batch** at score 12, effort 2. The next step is to compare its proposed sparse UTF-8 index against rust-analyzer's existing wide-character metadata, a sorted-query cursor and simdutf on the pinned TypeScript and Ruby source corpora. Validate the query mix and sources before claim. The Arrow run-end encoder remains a useful comparator for state changes, with FastLanes informing the fused control. That study keeps its current rank. [Arrow run-end encoding](https://arrow.apache.org/docs/python/generated/pyarrow.compute.run_end_encode.html) · [FastLanes layout](https://www.vldb.org/pvldb/vol16/p2132-afroozeh.pdf)

Chicago daily housekeeping had already recorded the release and installation check for November 29.
