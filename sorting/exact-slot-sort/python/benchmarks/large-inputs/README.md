# Million-key sorting and key-type study

[Algorithm guide](../../../README.md) · [Python implementation](../../README.md) · [Research paper](../../../Exact-Slot-Sort.pdf)

## Overview

All five candidates in Java, Rust, Python and Ruby sort seven families of **1,048,576 unsigned 64-bit keys**. The study also exercises signed integers, finite binary64 values, and fixed-width byte identifiers through documented order-preserving encodings. These encodings are prepared before timing. Each timed method accepts and returns its native unsigned-key container. The corpus is separate from the original 44-cell experiment.

| Family | Original domain and construction | What is checked |
| --- | --- | --- |
| `timestamp_ns_strata` | Synthetic high-base nanosecond timestamps, with one pseudorandom tick in each of 1,048,576 consecutive width-65,536 cells, then shuffled | A rank-predictable structured input |
| `uniform_u64` | Independent uniformly sampled full-width words | Broad unsigned distribution |
| `unsigned_edges_skew` | Sixteen of every seventeen draws come from nine anchors around 0, 2³², 2⁶³ and 2⁶⁴−1. The remaining draws are uniform words. Shuffle after inserting all boundary anchors | Duplicates, skew and unsigned high-bit ordering |
| `signed_i64_deltas` | Signed tick deltas concentrated near zero, with explicit min/max int64 probes. Translate each integer by +2⁶³ into the unsigned key space | Full decoded output compared with independently sorted signed Python integers |
| `finite_binary64` | Uniform random IEEE-754 bit patterns conditioned on finite values; explicit ±0, smallest subnormals, minimum normal and maximum-magnitude numbers. Complement a negative bit pattern, or flip the sign bit of a nonnegative pattern | Every decoded output bit pattern compared with a numeric reference that orders −0 before +0 |
| `ascii8_identifiers` | A shuffled set of unique, eight-byte ASCII IDs (`ID` plus six uppercase hexadecimal digits). Interpret each as one unsigned big-endian word | Full decoded output compared with native bytewise lexicographic ordering |
| `uci_voltage_centivolts` | First 1,048,576 observed voltage values from UCI's household electricity archive. Read 1,052,645 source records, omit 4,069 missing values, parse decimal volts exactly as integer centivolts, then shuffle the same observed multiset per trial | A measured, duplicate-heavy sensor distribution at million-record scale. [UCI archive and attribution](https://doi.org/10.24432/C58K54) |

## Key contracts

| Language | Native input | Boundary and type tests |
| --- | --- | --- |
| Java | A primitive `long[]` containing the raw bits of unsigned 64-bit keys | All five classes sort values on both sides of the sign bit in unsigned order. Negative Java `long` bit patterns represent the upper half of the unsigned domain. Passing `double[]` or `String[]` fails compilation |
| Rust | A mutable `&mut [u64]` slice | All five crates sort 0, the high-bit boundary and u64::MAX. Passing `f64` or string slices fails compilation |
| Python | A mutable list of Python integers in [0, 2⁶⁴−1] | The five implementations are tested with uint64 extrema, raw floats, raw strings, negative integers and above-range integers. The final four cases probe behavior outside the domain. Their observed outcomes are recorded without creating a support guarantee |
| Ruby | An Array of Ruby Integers in [0, 2⁶⁴−1] | The same five runtime probes cover all candidate modules. A particular unsupported input can reach a native fallback or return a coincidentally sorted result |

The finite-float encoder rejects NaNs and infinities. It preserves binary64 values and a defined order of signed zero. The byte-ID encoder requires exactly eight ASCII bytes, using bytewise order without locale or Unicode collation. The published key sorters accept bare keys and have no record-payload or stability contract. The generator makes complete semantic-order comparisons for every signed, float and byte-ID fixture. The language harnesses then independently validate every sorted encoded output. Type conversions and object construction specific to these three logical domains are outside benchmark timing.

## Measurements and artifacts

Every family has one discarded warm-up and three measured repetitions. Synthetic random values and/or order use SHA-256-derived independent seeds. IDs and measured voltages retain their underlying sets across repetitions. Java and Rust sort primitive arrays/slices. Python list and Ruby Array results include any conversion both to and from a numeric-library representation when selecting the best same-container baseline. Typed-only NumPy and Numo results are separately identified. The four original panels use 12 Java methods, 10 Rust, 14 Python, and 10 Ruby. They share the same materialized files and serialized timing lock. They check sorted outputs element by element outside timing. These timings cover a single Apple M1 Pro without isolation or affinity pinning.

- [Comparison](comparison.csv) records the median candidate and fastest noncandidate same-container baseline in ns/key for each of the 140 language/family/candidate cells. Ratio is baseline time divided by candidate time. The table also includes the median and range of three seed-paired ratios, plus fast-path counts.
- [Method timings](method-summary.csv), [route frequencies](route-counts.csv), and [raw trials](raw) retain all observed methods and decisions. The five candidate names in the CSV are the original study IDs mapped to their publication directories in the [sorting harness README](../README.md).
- [Type probes](type-probes.csv) records actual dynamic and compile-time outcomes. The [fixture manifest](fixture-manifest.csv) pins every generated input by SHA-256. Large binary fixtures are regenerated in a scratch directory.

## Reproduce

From this directory, use the Java, Rust, Python and Ruby environments described in the corresponding Exact Slot Sort benchmark READMEs. Build the Java Benchmark classes with the pinned fastutil jar, and build the Rust sort-study executable in release mode with native CPU tuning. Ruby needs Numo NArray Alternative 0.12.0 and CSV 3.3.5. Python needs NumPy 2.5.5. The reference run used CPython 3.12.13, CRuby 4.0.6 with YJIT disabled, Corretto 25, and rustc 1.95.0.

```sh
scratch=$(mktemp -d)
curl -fL 'https://archive.ics.uci.edu/static/public/235/individual+household+electric+power+consumption.zip' -o "$scratch/uci.zip"
python3.12 generate.py --uci "$scratch/uci.zip" --output "$scratch/fixtures"
cmp fixture-manifest.csv "$scratch/fixtures/manifest.csv"

export STUDY_JAVA_CP="/path/to/compiled/classes:/path/to/fastutil.jar"
export STUDY_RUST_BIN="/path/to/release/sort-study"
export STUDY_PYTHON="/path/to/python-with-numpy" STUDY_RUBY="/path/to/ruby-with-numo"
export STUDY_JAVA="/path/to/java"
sh run.sh "$scratch/fixtures" "$scratch/raw"
python3.12 summarize.py "$scratch/raw" "$scratch/results"

python3.12 type_checks.py --ruby "$STUDY_RUBY" --rustc /path/to/rustc \
  --javac /path/to/javac --java "$STUDY_JAVA" --output "$scratch/type-probes.csv"
```

All input generation, hash checks, decoding to the harness's native container, reference sorting and output comparisons take place outside the timer. The timing interval covers each sorting method and its internal allocation, fallback and write-back. The results do not measure end-to-end sorting of a boxed float list or string-record array.

## Recorded results

All 966 measured output vectors matched their full references. Only the timestamp-strata family produced a lower candidate median than the fastest matching-container baseline in Java, Rust or Ruby. In Java, One-Spill Sort took 2.40 ns/key against 5.31 for matched buckets. In Rust it took 2.93 against 6.77. In Ruby, Exact Slot Sort took 90.97 against 110.91 for the Numo round trip. In Python, the fastest candidate on that family took 118.53, compared with 69.04 for NumPy's conversion-inclusive quicksort. On real voltage, compressed counting took 1.19 ns/key in Java and 0.82 in Rust, ahead of every candidate. Eighty probes recorded native uint64 success and observed unsupported-input behavior across all five implementations in the four languages.
