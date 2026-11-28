# Can last-write ranks accelerate stable merging?

A stable merge of two already sorted arrays has a simple destination formula. For a record at position i in the left array, add the number of strictly smaller keys in the right array. For a right record, add the number of left keys less than or equal to it. The asymmetry keeps ties in left-before-right order. Within either stream, adding its own position preserves its original relative order. Sorted streams permit these opposing ranks to be formed by overwriting the final one-based index at each tick, then carrying the maximum forward. We tested whether computing those ranks made a stable merge faster on public values.

| Input family | Rank scatter wins / measurements | Median time divided by fastest independent control |
|---|---:|---:|
| NYC taxi, real vendor streams | 13 / 32 | 1.013 |
| PBBS uniform, two sorted halves | 0 / 2 | 1.180 |
| PBBS exponential, two sorted halves | 0 / 2 | 1.994 |

The rank-scatter destination approach was the best of three rank variants on the taxi data. It also lost to its strongest competitor on both PBBS generator outputs in both workers. Two-sided equal-key chunk copies and a one-sided rank table gave median taxi ratios of 2.894 and 1.975. This pilot supplies a failed transfer of the interval optimization to a stable sorting primitive. It supplies no general sorting performance qualification.

## Inputs and methods

Each input record is a 16-byte pair of unsigned 64-bit fields carrying key and unique payload. The taxi series uses February and October 2019 yellow-trip Parquet records. On days 02, 05, 08, 11, 14, 17, 20 and 23, select VendorID 1 or 2 pickups from 07:00 through the end of the day, retaining the earliest 32,768 events by civil-second key and source row order. Keep the original file row number as payload. Split by actual vendor and stable-sort each source by pickup second before timing. These are 16 distinct physical dates and two workers on the same events. [NYC TLC trip record data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)

For PBBS, take each unmodified million-key text output of the official randomSeq and exptSeq generators at the pinned PBBSbench revision, using the repository's checked lossless uint64 conversion. The million-key size is a scaled variant of the official 10-million-key configuration. The pilot assigns sequential source-position payloads, splits the input at 500,000, and stable-sorts each half before timing. PBBS supplies the generation algorithms and original key sequences. The stable merge, payloads, split, and timing contract are this pilot's design. [PBBSbench source at the measured revision](https://github.com/cmuparlay/pbbsbench/tree/3932578095bb73a2b5dbf8102ed5ebe3f5041b19) · [original fixture-generation study](../../../../../sorting/exact-slot-sort/python/benchmarks/public-workloads/pbbs/)

Three deterministic controls cover 1,024 copies per key, disjoint key ranges, and exactly alternating source keys. Each contains 16,384 records per source. Every method shares the disjoint-range shortcut, so timing order on those fixtures is uninformative. All 21 fixture pairs have checked SHA-256 digests. [Raw input provenance](source-hashes.csv) · [derived stream sizes and digests](results/fixture-hashes.csv)

There are seven independent rivals. They are the system libc++ std::merge, an explicitly conditionally selected two-cursor loop, an eight-key lookahead with binary-search chunk copying, one- and eight-stream conventional histogram indices with destination scatter, eight-stream histogram indices with two-sided chunk copy, and eight-stream histogram indexing of one side. A competitor's best time is selected separately on each input/worker. All ten methods run on exactly the same sorted inputs and caller-preallocated destination. Allocation of internal rank/count tables, construction, and materialization are timed. Two fresh processes use seeds 41 and 73 to shuffle fixtures and methods. Every method/query gets one excluded warmup and at least six measured calls totaling at least four milliseconds. The entire output, keys and payloads, must equal a stable sort of concatenated sources after every call. The study ran on one Apple M1 Pro with Apple clang at -O3 -mcpu=native. It did not compare parallel merge path or a specialized SIMD pair merger; either could further strengthen the baseline. [Adaptive galloping in CPython](https://github.com/python/cpython/blob/main/Objects/listsort.txt) · [Merge Path paper](https://arxiv.org/abs/1406.2628)

[Full raw observations](results/) · [per-fixture strongest controls](results/paired.csv) · [generators and summary](results/summary.csv) · [compiler](compiler.txt)

## Reproduce

From the repository root, start with the two TLC Parquet files, named yellow-2019-02.parquet and yellow-2019-10.parquet in TAXI_CACHE, and the original PBBS u64le input files in PBBS_DATA. The pinned PBBS study linked above generates those files. The source checksums are in this directory. Use NumPy, PyArrow 19.0.1, Python 3, and Apple clang or an equivalent C++20 compiler on Arm.

```sh
study=intervals/rank-raster-profile/python/benchmarks/stable-merge-transfer
out=/tmp/rank-merge
mkdir -p "$out"
python3 "$study/prepare.py" "$TAXI_CACHE" "$PBBS_DATA" "$out/fixtures"
cmp "$out/fixtures/manifest.csv" "$study/results/fixture-hashes.csv"
python3 "$study/run.py" "$out/fixtures" "$out/results" "$out/timing.lock" .
python3 "$study/summarize.py" "$out/results"
```
