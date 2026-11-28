# Research run closeout · November 28, 2026

## Cap and Select

- **Completed.** Pinned eight January Wikimedia hours containing 8,228,446 observed desktop rows. Replayed two paired discovery workers and 64 separate memory measurements. Executable tests checked 952 rank fixtures across seven implementations. Lean verified lane reduction, exact low-bin selection and adjusted tail ranks. Three deliberately changed models failed the checks. [Protocol and reproduction](../../../selection/cap-and-select/python/benchmarks/) · [Proof](../../../selection/cap-and-select/CapAndSelect.lean)
- **Result.** The striped kernel used 0.26561 and 0.26444 of measured control time at the paired medians. It won all eight hours in both workers. Every requested rank landed inside the cap. The matched single-table comparison isolates a large striping gain. Upstream Zstandard already uses four-table striping for byte counts. [Paper and evidence](../../../selection/cap-and-select/) · [Zstandard histogram](https://github.com/facebook/zstd/blob/v1.5.7/lib/compress/hist.c)
- **Outstanding.** Keep the candidate fixed and the study active. Adapt the pinned Zstandard histogram to the same uint32 API, charging byte conversion, the exact spill count, correction for values exactly 255 and exact tail selection. Compare on January as exploratory evidence, then freeze the stronger control set before opening July. Proceed to independent confirmation only if the unchanged candidate clears the stronger screen. Platform and packaging qualification are pending.
- **Housekeeping.** The November 28 guides and comparators review was already recorded. [Ledger](../housekeeping.json)

## Queue research and reranking

| Lead | Evidence and decision |
|---|---|
| Capped exact quantiles | **Keep active at score 8.** Exact bucket multiselection and adjusted ranks have prior art. The discovery result tests this particular representation and workload. Match the Zstandard control before advancing. [Exact bucket multiselection](https://icl.utk.edu/files/publications/2019/icl-utk-1310-2019.pdf) · [Zstandard source](https://github.com/facebook/zstd/blob/v1.5.7/lib/compress/hist.c) |
| Event filtering in JSON lines | **First ready at score 8.** The guarded prefix must keep exact field semantics. simdjson already offers streaming batches, and Sparser supplies a selective filtering baseline. [simdjson](https://github.com/simdjson/simdjson/blob/master/doc/iterate_many.md) · [Sparser](https://github.com/stanford-futuredata/sparser) |
| Covered length and posting-list thresholds | **Retain order.** BEDTools sorted merge supplies a direct interval control. CRoaring separates Boolean intersection and cardinality, so the threshold-one and larger regimes still need distinct controls. [BEDTools merge](https://bedtools.readthedocs.io/en/latest/content/tools/merge.html) · [CRoaring](https://github.com/RoaringBitmap/CRoaring/blob/master/include/roaring/roaring.h) |
| Batched lookup into run-end encoded columns | **Defer a new entry.** Arrow already binary-searches ordered run ends. Sorted batches admit ordinary merge, with binary and galloping search for sparse access. A new study needs a reproducible workload and a mechanism beyond the merge studied in Clock Repair. [Arrow format](https://arrow.apache.org/docs/format/Columnar.html) · [Arrow C++ array API](https://arrow.apache.org/docs/cpp/api/array.html) · [Clock Repair](../../../searching/clock-repair/) |

No ready rating changed. Resume Cap and Select with the equivalent upstream histogram challenger.
