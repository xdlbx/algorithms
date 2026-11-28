# Sorting qualification after stronger controls

**Historical release study.** This panel explains earlier decisions on targeted inputs. The current release rule also requires evidence on applicable independently published workloads. [Current public benchmark evidence](../public-workloads/)

Five of the nine previously qualifying implementation entries retained a matching family and size across four panels. Four entries lost every previously qualifying cell. The study ran 60,576 measured, fully output-checked method calls on a shared Apple M1 Pro. Every historical qualification row was re-examined. [Previous 14 qualifying rows](historical-qualifying-cells.csv) · [Package decisions](decisions.csv) · [All cell summaries](cells.csv) · [Seeds](seeds.csv) · [Named head-to-heads](duels.csv) · [Timing data](raw/)

| Entry | Family and size passing all four | Two new-panel median candidate fractions | Decision |
|---|---|---:|---|
| One Spill C++ | One late spill, 4,096 | .645, .645 | Retain |
| One Spill Java | One late spill, 65,536 | .789, .791 | Retain |
| One Spill Rust | One late spill, 4,096 | .557, .543 | Retain |
| Twin Bucket C++ | Two late collisions, 4,096 | .633, .625 | Retain |
| Mean-Width C++ | Shuffled UCI seconds, 4,096 | .746, .744 | Retain on this smaller family only |
| Any-Spacing Java | None | 2.491, 2.530 on width-five jitter at 65,536 | Withdraw |
| Mean-Width Java | None | 1.359, 1.364 on UCI seconds at 65,536 | Withdraw |
| Mean-Width Python, optional native ordinary list | None | 1.031, 1.044 on UCI seconds at 65,536 | Withdraw |
| Mean-Width Ruby, optional native ordinary Array | None | 1.047, 1.034 on UCI seconds at 65,536 | Withdraw |

Each fraction divides candidate time by the minimum time among all other same-contract methods for that seed. Smaller values favor the candidate. Claiming a family requires an actual placement/repair for each seed, every seed strictly below 1, and median at most 0.90 in each panel. Both independent panels also favor Java One Spill at 4,096, but a remeasurement on the previous nine fixtures included one slower paired call. Its clean four-panel evidence is the 65,536 case.

The required competitors change the conclusions. A direct bitmap fits the distinct keys in the width-five jitter case and wins in all 18 fresh Java trials. On 65,536 equally spaced values, an arithmetic progression verifier can check the inferred spacing and every occupied rank before linear writeback. It beat Java Mean-Width on both previously qualifying cells. C++ Mean-Width lost its earlier 65,536-key wins on stride three and real seconds. Its surviving 4,096-key case covers regularly sampled meter timestamps shuffled for input. Ruby and Python package comparisons pay the same marshaling cost for every alternative native method. Same-loader progression is usually the strongest alternative, with direct bitmap also competitive on stride three.

## Methods

The study uses the candidates in the actual release commit, all original controls and siblings from their language drivers, and four new controls. They have the same general input/output contract without a sorting promise, preknown spacing, uniqueness guarantee, preallocation, or precomputed metadata. New controls either write exact sorted outputs or invoke their language's complete unsigned comparison sort. All observed bounds and full outputs were validated. [Original source identity for each released build](source-identities.csv) · [C++ controls](strong.hpp) · [Java controls](Strong.java) · [Rust controls](strengthened.rs)

- The unique bitmap allows at most 64n bits. It falls back when the span exceeds its budget or any repeated value is detected.
- The general histogram permits 16n counters and accepts duplicates. It checks range and allocation length before materializing the histogram.
- The progression verifier fits the two extrema and count, rejects nonintegral strides, checks divisibility and membership at every key, and marks a unique rank before writing the arithmetic progression. It uses an integer inverse for the stride's odd part and checks the low bits and range. The accepted rank reconstructs an ordinary in-range uint64 coordinate exactly.
- The GCD bitmap measures the actual greatest common divisor of input offsets, caps the occupied rank domain at 64n bits, validates uniqueness and emits sorted representatives. Nonconsecutive cadence samples are supported.

The new Python and Ruby controls reuse the exact public checked loader of Mean-Width and its native copy-in/copy-out bridge, changing only the C++ sorting function. The other four compiled siblings also run through this bridge. The loader has only the Mean-Width route vocabulary, so the ABI adapters return a successful status for completed alternative methods. Exact-output checks validate their behavior. Raw preconverted-array NumPy and Numo rows are retained and excluded from the ordinary-list/Array decision. Candidate routes in the published decisions come from its real public implementation. [Input geometry and independent eligibility for these fast paths](geometry.csv)

## Fixtures and timing

The historical archive supplies identical original five-seed and prior nine-seed data for every applicable match. The native-wrapper original fixtures at the two tested 65,536-key cells are byte-identical to the primary corpus. Two separate new nine-seed panels draw random permutations and residuals under distinct hashed seed namespaces. The held-out panels include the seven qualifying family/size combinations and four 4,096-key controls: random full-width unsigned integers, a near-progression with a duplicate and a missing rank, nonconsecutive cadence, and bounded values with uint64 extreme outliers. Every method sees the same bytes, and every independent new fixture hash was checked against all earlier hashes. These fixtures independently replicate the permutations and jitter, while reusing the same real time sequence. [Plan](plan.md) · [All fixture IDs and SHA-256](fixture-records.csv)

Each candidate/competitor processes an independently copied input. Its timed region includes fallback and allocation, and the native public boundary includes conversion and writeback. Full-sequence comparisons, decoding, independent input preparation, and hashing occur outside. The historical method-order RNGs interleave the expanded control list. All structures run one warm-up per panel/cell and three measured full calls per seed, spread over three passes. Seed time is the exact median of those three calls. Ranking uses exact paired rational fractions; the displayed values are rounded. No call was excluded on timing grounds. The same host advisory file lock serialized languages and studies; normal interactive CPU, cache, allocation, and operating-system activity remained. The benchmark covers these applications and input sizes on one host. The comparisons do not establish a universal result.

Recorded software: Apple clang 17.0.0, Amazon Corretto 25.0.5.1, Rust 1.95.0, CPython 3.12.13 with NumPy 2.5.5, Ruby 4.0.6 with numo-narray-alt 0.12.0, Apple M1 Pro, macOS 15.7.7. C++ used -O3 -DNDEBUG -mcpu=native and Highway VQSort. Rust used an optimized native-target release build with locked dependencies. The Java suite includes fastutil 8.5.16, whose JAR digest the builder verifies. Go has a separate study.

## Replay

From a checkout containing 63bc7a93e7c3dac07ce7f686d8ca03a3a8b33bc2, provide an external new directory, clang++, current JDK, stable Cargo/rustc, a Python interpreter with NumPy, and Ruby with numo-narray-alt and fiddle. Set FASTUTIL_JAR to the fastutil 8.5.16 JAR. Provide enough disk space for generated fixtures and isolated builds. The replay builds its own Highway library from the archive in the research repository unless VQSORT_LIB is explicitly set. The shared lock needs a POSIX host.

```sh
FASTUTIL_JAR=/path/to/fastutil-8.5.16.jar PYTHON=/path/to/python RUBY=/path/to/ruby \
  bash replay.sh /path/to/private-algorithms /path/to/new-audit
```

To recompute the retained summaries, run `python3 audit.py` here. No benchmark dependencies are needed for analysis. The C++ controls passed 37,828 full-output comparisons with undefined-behavior sanitization. The Java control tests passed 45,324 comparisons against an unsigned boxed-JDK reference. Rust tests check 9,331 exhaustive arrays per method plus adversarial stride and boundary cases. Further actual package or publication changes are separate from this audit.
