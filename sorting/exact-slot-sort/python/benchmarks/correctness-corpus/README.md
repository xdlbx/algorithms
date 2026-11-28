# Cross-language sorting correctness corpus

All **28 entry points** returned the exact expected sequence and route on **12,626 cases each**, for **353,528 full-sequence comparisons**. Every entry processed 12,304,134 input keys, including six separate arrays of 1,048,576 elements. This is an untimed correctness test. It does not contribute observations to the release performance gate. [Per-port results](port-results.csv) · [Family coverage](family-coverage.csv) · [Input and oracle hashes](verification.json)

The five sorting algorithms share one corpus across C++, Java, Python, Ruby and Rust. Mean-Width also runs through its direct C ABI and the public Python ctypes and Ruby Fiddle loaders. All suites compare every output word, in order, including duplicates. An independent stable, eight-pass byte-distribution routine computes the expected vectors. Corpus generation cross-checks it against Python's comparison sort. A second oracle counts repeated bin ranks in the sorted reference using arbitrary-precision integer division. Each language must also return the expected placement, pair, repair, trivial or fallback route.

| Case group | Coverage |
|---|---|
| Exhaustive sequences | Every sequence of lengths zero through six over four small keys and zero through five over four keys spanning the unsigned boundary |
| Permutations | All 5,040 permutations of seven distinct keys including zero, 2⁶³ and UINT64_MAX |
| Size boundaries | Fourteen shapes across empty, singleton, two-key, ordinary and power-of-two adjacent sizes through 65,537 keys |
| Patterns | Ascending, reversed, all equal, duplicate skew, alternating extremes, organ pipe, nearly sorted, seeded uniform words, aligned/translated strata, single/two late collisions, triple collision and one distant outlier |
| Real data | UCI household electricity timestamps and centivolt readings at 257, 4,096 and 65,536 keys, in source order and reproducibly shuffled |
| Million-key arrays | Uniform uint64 words, duplicate skew, aligned strata, one late collision, two late collisions and a distant outlier |

The native ABI uses integer return codes 0, 1, 2 and 3 for trivial, placed, pairs and collision fallback. The C runner maps these codes to the algorithm’s route names before comparison. No valid-input route exceptions occurred. An additional 15 interface checks cover invalid and oversized values, unsupported containers, Ruby’s frozen arrays, C null and impossible-length arguments, and valid unaligned C storage. The loaders preserved caller data on all rejected values tested. Allocation failure under memory pressure is outside this corpus. [Native interface checks](native-edges.csv)

## Reproduce

Use a checkout containing all five original sorting implementations and the checked-in UCI slices. The retained run used the same Apple M1 Pro and toolchains as the release qualification panel. The driver uses Python 3.9+, a C++20 compiler, JDK 17+, rustc with the 2021 edition, and Ruby with Fiddle available. It builds the ABI library from source. The Python test needs only the standard library. On macOS or Linux, run from this directory with sufficient space for the 188 MiB corpus and additional corpus indexes and compiler outputs.

~~~sh
python3 run.py /absolute/path/to/research-checkout /tmp/sorting-correctness
cmp verification.json /tmp/sorting-correctness/verification.json
cmp port-results.csv /tmp/sorting-correctness/port-results.csv
cmp native-edges.csv /tmp/sorting-correctness/native-edges.csv
~~~

The driver accepts compiler and runtime paths through CXX, JAVAC, JAVA, RUSTC and RUBY. Choose the Python interpreter when invoking run.py. Each case in the generated manifest records SHA-256 for both the argument vector and the reference vector. The corpus is written in little-endian order. Per-case route transcripts are emitted into the chosen scratch directory and reconciled against the manifest when every driver exits successfully. The UCI timestamp and voltage columns come from Hebrail and Berard's *Individual Household Electric Power Consumption*, CC BY 4.0. [Upstream dataset](https://doi.org/10.24432/C58K54) · [Corpus generator](generate.py) · [Build and verification driver](run.py)

## C++ and Rust instrumentation

Each C++ port exposes its differential suite through CMake/CTest. Each Rust crate exposes its tests through Cargo. The [instrumentation report](compiled-coverage.csv) separately records what the small, local unit suites exercised in each production source file. It excludes the test code. Rust's stable coverage instrumenter does not emit branch counts here. Blank counts represent unavailable measurements. Full-corpus differential results above use separate executables and should not be inferred from unit-test line percentages.

To reproduce these counters, run python3 compiled_coverage.py /tmp/compiled-coverage.csv with Clang, CMake, CTest, Rust and its llvm-tools-preview component installed. On macOS point LLVM_COV and LLVM_PROFDATA to the executables from xcrun. The script creates temporary instrumented builds and checks every suite before producing the report.

The full, separately instrumented Rust corpus reached **414/414 executable production lines** across the seven crates: every sorting fixture and every independent interval-oracle fixture passed. [Per-crate line totals](rust-corpus-coverage.csv). To reproduce, run python3 rust_corpus_coverage.py /path/to/corpus.bin /tmp/rust-corpus-coverage.csv from this directory with llvm-tools-preview installed. Stable Rust did not report branch counters for this run.
