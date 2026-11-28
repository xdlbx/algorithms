# CMU PBBS integer sort

This study ran the public Problem Based Benchmark Suite (PBBS V2) integer-sort generators, reference executables and output checker. It covers the two default key-only distributions at the official small size of 10,000,000 and a scaled diagnostic of 1,000,000. The two other default distributions carry auxiliary data and specify stable key/payload ordering. They require an API that moves payloads with their keys. The V2 large size is 100,000,000. The results here cover a subset of ISORT. [Maintainers' specification](https://cmuparlay.github.io/pbbsbench/benchmarks/integerSort.html) · [Pinned benchmark implementation](https://github.com/cmuparlay/pbbsbench/tree/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort) · [Official small configuration](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/bench/testInputs_small)

## Findings

All 540 calls to the research implementations matched the entire checker-certified output. Each encountered a collision or an invalid predicted range and sorted via fallback. Across the 80 candidate/implementation/language/distribution/size cells with five measured rounds, zero had a median faster than the fastest applicable external control. Three of the 400 paired ratios favored a candidate on an individual round, all in Ruby. These figures include both Mean-Width language bindings and the secondary JavaScript BigInt export. [All comparisons](results/candidate-summary.csv) · [Complete correctness record](results/checks.csv)

At the official small size, running on the same uint64 inputs and with one worker produced the following C++ comparison. Times are median milliseconds for five measured calls. Ratios are medians of paired PBBS parallel-template time divided by candidate time, including PBBS result writeback.

| C++ sorter | Uniform ms | Uniform PBBS / candidate | Exponential ms | Exponential PBBS / candidate |
|---|---:|---:|---:|---:|
| Exact-Slot | 633.64 | 0.0803× | 450.55 | 0.1544× |
| One-Spill | 638.67 | 0.0801× | 448.20 | 0.1549× |
| Twin-Bucket | 636.22 | 0.0797× | 451.31 | 0.1531× |
| Any-Spacing Pair | 647.19 | 0.0789× | 454.61 | 0.1526× |
| Mean-Width Pair | 634.36 | 0.0800× | 451.56 | 0.1538× |

The fastest external method by median took 50.68 ms on uniform keys (PBBS parallel template, one worker) and 63.45 ms on exponential keys (dense counting). [Per-round C++ measurements](results/cpp.csv)

| Languages | Implementations checked | 1M per distribution | 10M per distribution |
|---|---|---|---|
| C++ | Five public sorters | Five measured rounds | Five measured rounds |
| Java, Rust, Go | Five public sorters each | Five measured rounds | One correctness pass |
| Python, Ruby | Five public sorters each and their Mean-Width native binding | Five measured rounds | One correctness pass |
| Swift | Public Mean-Width | Five measured rounds | One correctness pass |
| JavaScript | Public Mean-Width number-lane and BigInt-reference exports | Five measured rounds | One correctness pass |

## Inputs and controls

The unmodified programs `randomSeq -t int N file` and `exptSeq -t int N file` generated each PBBS `sequenceInt` file. Their internal seed is fixed. The first family is uniform on [0,N), and the second concentrates repeats according to the generator's exponential distribution. At 10 million keys, they produced respectively 6,321,400 and 2,293,652 distinct values. SHA-256 identifies both textual inputs and the exact zero-extended little-endian uint64 representations used by the research ports. [Input and reference digests](results/fixtures.csv) · [Key profiles](results/input-profiles.csv)

For every fixture the supplied `isortTime.C` driver invoked both PBBS radix references on its native 32-bit unsigned type. Serial radix ran with one Parlay worker, and parallel radix ran with one and four workers. At the official 10M size we passed the same `-b 24` as `testInputs_small`; the scaled input uses `-b 20`. The original driver performed its own one-second warm-up and three timed rounds. The supplied `isortCheck` accepted all three returned arrays for each input. Their serialized outputs were byte-identical. The checker verifies type and length, independently sorts the input and compares it with the output. [Original driver times](results/official-driver.csv) · [Checker source](https://github.com/cmuparlay/pbbsbench/blob/3932578095bb73a2b5dbf8102ed5ebe3f5041b19/benchmarks/integerSort/bench/isortCheck.C)

The paired C++ experiment used fresh unsigned 64-bit vectors of the same values for the five public sorters, `std::sort`, adaptive byte radix, fitted dense counting, and the two original PBBS kernel templates instantiated for uint64 with one worker. PBBS returns a new sequence, so the timed adapter copies it back into the caller's vector. The baseline column for this particular comparison is `median_pbbs_parallel_w1_over_candidate`. Upstream 32-bit/4-worker observations follow a different contract and are recorded separately. [C++ adapter](src/cpp.cpp) · [Raw paired C++ results](results/cpp.csv)

Java, Rust, Go, Python, Ruby, Swift and JavaScript received the identical values and full checker-validated answer. Java, Rust and Go also used a counting control with the generator's known [0,N) domain. Java used its primitive arrays library sort, valid for the nonnegative values used here. Rust included stable and unstable standard sorts. Go used `slices.Sort`. Python and Ruby included their language built-ins and appropriate NumPy and Numo conversion-inclusive controls. Both also exercised the opt-in, validated C++ Mean-Width binding on ordinary lists or Arrays. Swift and JavaScript exercised the public Mean-Width implementation alongside their built-in sort, adaptive byte radix, range-detecting histogram and a histogram supplied the public domain bound. JavaScript tested both exports of the shipped module on BigUint64Array. Its primary named export is `sort`; the separately measured BigInt reference is `sortBigIntReference`. Every complete result was compared element-for-element; I/O, reference loading, input copying and the correctness assertion were outside timed calls. Candidate allocation, conversion and writeback were inside.

## Reading the results

One warm-up and five measured repetitions were performed for each method at 1M across all eight languages, and also at 10M in C++. The other seven languages completed one correctness pass at 10M. A reader should use the result ratios only on the repeated cells. Within each repetition methods ran in a pseudorandom order on the same deterministic input. Ratios divide the fastest competing time for that repetition by the candidate's time, then take the median. Values above 1 favor the candidate. The fastest-by-median control is also shown and can differ from the winner on an individual repetition. The study tests repeatability on these fixed inputs on one shared desktop. It supplies no independent fixture seeds or multi-machine evidence. [Candidate-level paired measurements](results/candidate-summary.csv) · [Checked calls and routes](results/checks.csv) · [Original plan](PLAN.md)

## Reproduce

Use the checkout containing the five source sorters, their Go modules, the two ABI 1 wrappers, and a separate build directory. The driver fetches only pinned PBBS sources and its ParlayLib submodule and generates the inputs locally. It requires a C++20 compiler, Python with NumPy, Java 17+, Rust supporting edition 2021, Go 1.22+, Ruby with Numo NArray Alternative and Fiddle, Node.js, Swift 6 and CMake 3.16+ for the optional library.

```sh
python3 reproduce.py --root /path/to/algorithms --work /tmp/pbbs-isort-run
```

`CXX`, `JAVAC`, `JAVA`, `RUSTC`, `GO`, `RUBY`, `SWIFTC`, `NODE`, `PBBS_PYTHON` and `CMAKE` can specify installed tools. `PBBS_MEAN_LIBRARY` may name a prebuilt ABI 1 shared library. The measured host was an Apple M1 Pro with 16 GiB memory and macOS 15.7.7. All authoritative benchmark processes used the collection's advisory timing lock. Fixture conversion and compilation occurred outside measurements. The C++ build used Apple Clang 17, C++20, `-O3`, `-DNDEBUG` and POSIX threads. Both upstream projects use MIT licenses. [Tool versions](results/toolchains.txt) · [Measured source hashes](results/source-files.csv) · [PBBS license](licenses/PBBS.txt) · [ParlayLib license](licenses/ParlayLib.txt) · [Pinned ParlayLib source](https://github.com/cmuparlay/parlaylib/tree/f8e38c71efc209ff60cf31bce3723e74d3730832)
