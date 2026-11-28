# Original sorting release qualification

**Historical release study.** This panel explains earlier decisions on targeted inputs. The current release rule also requires evidence on applicable independently published workloads. [Current public benchmark evidence](../public-workloads/)

The stronger-control audit revisited every row that qualified in this panel. Five implementation entries retained at least one confirmed workload. The table below preserves the original control set and decisions. [Earlier decisions after retesting](../strengthened-controls/)

Four of the five sorting algorithms demonstrated a repeatable speed advantage on at least one tested language entry point. Exact Slot Sort beat several established controls but did not establish a material advantage over all four sibling algorithms on the same inputs. Its formal proof and empirical results remain valid research evidence. [Algorithm decisions](algorithm-decisions.csv) · [All 27 entry-point decisions](entry-decisions.csv) · [All 14 qualifying workload cells](qualifying-cells.csv)

## Supported performance claims

For each of the five original repetitions and nine independently generated confirmation repetitions, every eligible established method and every measured sibling had to take longer. For each repetition, divide candidate elapsed time by the lowest control elapsed time on that input. Each panel must have a median of these fractions at or below 0.90 (at least 10% less elapsed time). Ratios use exact integer fractions. For an even number of repetitions, the median averages the two central candidate/control fractions before computing the reduction. Each observation had to exercise successful placement, pair handling or spill repair. The original and confirmation workload family and size must match. The original measurement plan used a 1.05× guide. This later publication gate uses the stricter 10% reduction criterion on the same raw observations. Host replication and statistical confidence remain separate questions. [Confirmation plan](confirmation-plan.md)

| Algorithm | Qualified language and route | Witness | Original median | Fresh median | Worst of nine fresh pairs |
|---|---|---|---:|---:|---:|
| Any-Spacing Pair Sort | Java, pairs | Non-dyadic triple, 65,536 | 1.218× | 1.160× | 1.019× |
| Mean-Width Pair Sort | C++, placed | Meter timestamps in seconds, 4,096 | 1.727× | 1.635× | 1.480× |
| Mean-Width Pair Sort | Java, placed | Stride three, 65,536 | 1.216× | 1.434× | 1.071× |
| Mean-Width Pair Sort | Python, optional public native loader | Meter timestamps in seconds, 65,536 | 1.953× | 2.138× | 1.853× |
| Mean-Width Pair Sort | Ruby, optional public native loader | Meter timestamps in seconds, 65,536 | 1.313× | 1.486× | 1.403× |
| One-Spill Sort | C++, repaired | One late collision, 4,096 | 1.538× | 1.567× | 1.117× |
| One-Spill Sort | Java, repaired | One late collision, 65,536 | 1.252× | 1.285× | 1.173× |
| One-Spill Sort | Rust, repaired | One late collision, 4,096 | 1.843× | 1.936× | 1.306× |
| Twin Bucket Sort | C++, pairs | Two late collisions, 4,096 | 1.590× | 1.447× | 1.195× |

The original public native panel included the pure Mean-Width port, ordinary-container libraries and an FFI standard-sort comparator. The fresh panel adds all four other pure sibling algorithms and includes standard sorting behind the *same* public loader and conversions. Python’s fresh timestamp median was 26.60 ns/key and Ruby’s was 61.52 ns/key. Both lost on uniform words. The native paths require a built, separately loaded ABI-1 shared library. Pure Python and Ruby entries are reported independently.

Any-Spacing in C++, Twin Bucket in Java and Rust, and Mean-Width in Rust had a qualifying original result that did not reproduce under the full criterion. Twin Bucket in Rust separately beat every measured control on five 60,000-key UCI missing-minute fixtures. That particular family and size lacks an independent second panel. These entries remain pending. All other unqualified entries lacked a matched material advantage in the audited panels.

## Comparators and coverage

The primary archives cover 44 family/size cells in five languages, each with five repetitions. Additional evidence includes the three-repetition million-key study, the five-repetition missing-cell study, the public native binding study, native-O3 compiler experiments, the separate libdivide mechanism study, and the original C++ evaluation and real-trace archives. The three-repetition study, compiler panels with omitted siblings, and earlier predecessor-only panels provide context. The new panel covers nine prespecified families at two sizes with nine measured seeds per cell, plus one excluded warm-up. It yielded 9,720 verified timed outputs, with a further 756 ordinary-container native-panel outputs on 27 shared input fixtures. All five C++ headers exist as source implementations. The optional Mean-Width ABI also ships buildable C++ source.

The control set includes C++ Highway VQSort, Ska radix, TimSort, byte-LSD radix, counting, matched histogram/scatter buckets and libc++ sorting; Java JDK sorts, fastutil radix, LSD radix, compressed counting and matched buckets; and Rust's two standard-library sorts, radsort, compressed counting and matched buckets. Python includes list.sort and conversion-inclusive NumPy sorts and bounded histogram. Ruby includes Array sorting, prescanning, tally sorting and the Numo round trip. Typed-only NumPy/Numo observations have a distinct input/output contract and are excluded from ordinary-container ranking. Both control scopes and every named direct comparison are retained.

The original C++ port of Balanced Learned Sort was available only for the predecessor Exact Slot and One-Spill implementations and needed the documented Clang VLA initialization patch. Its seven-pair million-key jitter medians favored those two implementations by 5.39× and 4.95×, respectively. On one late collision, Exact Slot lost (0.41×) and One-Spill won (6.44×). On offset jitter and uniform inputs both lost. No BLS measurements are claimed for the other three algorithms. The compiler/libdivide data distinguish shipping integer division from experimental reciprocal variants. [All per-control results](named-controls.csv) · [External and sibling comparisons](paired-cells.csv) · [Source archive inventory and SHA-256](sources.csv)

Every new timed result passed the original harness's full element-by-element check. The run used an Apple M1 Pro, macOS 15.7.7, Apple Clang 17 with C++20 and native `-O3`, Corretto 25 with a 1 GiB heap, rustc 1.95 with a native-tuned release build, CPython 3.12.13 with NumPy 2.5.5 and CRuby 4.0.6 with Numo NArray Alternative 0.12.0. The native Ruby confirmation used Fiddle 1.1.8. Each timed process acquired the same advisory host lock. Compilation, input decoding and independent reference construction occurred outside timing. The Java, Python, Rust and C++ harness sources and the two public ABI loaders were loaded or freshly compiled from the research checkout. Ruby used the source modules. The operating system, JIT, caches and desktop workloads were not isolated.

## Reproduction

The complete input checkout used for the archive audit was `89c6745d151acc00c1d9b53268228d95e5f42660`. For publication layouts that retain this audit separately from historical research sources, clone the original repository with access to that revision, then detach the checkout at the commit above. Supply its root as `RESEARCH_CHECKOUT`. The audit scripts can run from a different directory.

To recalculate the tables from the retained raw data, run the following from this directory. Generated CSVs include all per-seed fastest controls, named pairwise results, route counts, raw source digests, per-entry status and per-algorithm status.

```sh
python3 audit.py "$RESEARCH_CHECKOUT" --out /tmp/sorting-release-analysis
cmp algorithm-decisions.csv /tmp/sorting-release-analysis/algorithm-decisions.csv
cmp qualifying-cells.csv /tmp/sorting-release-analysis/qualifying-cells.csv
```

To remeasure, use the following command in an environment with the versions above, the Ruby CSV, Numo and Fiddle gems, a JDK, Cargo, a C++ compiler, the standard archive tools for Highway, and access to the pinned fastutil jar. The script downloads the jar if needed and verifies its checksum. It regenerates and verifies the fixture manifest, builds, times and verifies the full panels under the existing host lock, then computes both archived and replayed results. It writes approximately 50 MiB of generated input fixtures into the requested scratch directory. The measured ratios will vary between runs.

```sh
export PYTHON=/path/to/python-with-numpy
export RUBY=/path/to/ruby-with-numo-csv-and-fiddle
export JAVA=/path/to/java JAVAC=/path/to/javac
export CARGO=/path/to/cargo CXX=/path/to/clang++
# Optional if already cached
export FASTUTIL_JAR=/path/to/fastutil-8.5.16.jar
./replay.sh "$RESEARCH_CHECKOUT" /tmp/sorting-release-replay
```

The [data generator](generate.py) pins the fresh namespace and the [manifest](fixture-manifest.csv) pins all 180 fixture hashes. The [public-loader subset](native-manifest.csv) pins the 30 ordinary-container fixtures, including warm-ups. [Five-language raw data](raw) · [Native loader raw data](native-raw) · [Per-language source rollups](languages.csv)
