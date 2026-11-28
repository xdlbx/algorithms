# Mean-Width Pair Sort with missing source cells

[Algorithm guide](../../../README.md) · [Python implementation](../../README.md) · [Research paper](../../../Mean-Width-Pair-Sort.pdf)

## Overview

This companion experiment tests a separate 60,000-key matrix. The original five-language 44-cell experiment is unchanged. See [the latency and acceptance table](results.md) for all fifteen language/workload combinations and [the paired-repetition figures](comparison.csv) for the matching and typed baselines.

| Workload | Construction | Measured geometry |
| --- | --- | --- |
| UCI seconds | Take the first 61,000 civil-second timestamps from the archived household electricity trace. Retain the first and last and omit 1,000 uniformly sampled interior positions before shuffling | Fitted width 61 seconds. Maximum bucket load 2. Across the five measured omission sets, 962–969 bins held two keys |
| Tight jitter | Use 61,000 width-60 source cells above 2⁶³. In successive triples, use within-cell offsets 59, a seeded draw from 0–59, and 0. Vary the 1,000 omitted interior cells and shuffle | Fitted width 61. The minimum gap across two retained indices is exactly 61. 19,656–19,688 bins held two keys |
| Single distant outlier | Shuffle the distinct keys 0 through 59,998 and the single key 3,600,060,000 | Fitted width 60,002. The initial bin held 59,999 keys and forced fallback |

The omissions in the first workload are imposed experimentally. The archived timestamps prior to removal are exactly sixty seconds apart. Jitter values are synthetic. In both structured workloads n=60,000, g=1,000, D=60 and gD=n. All five runtimes returned the pairs route on every measured structured input and collision_fallback on every measured outlier input. These counts establish successful or failed placement on this sample. They do not imply a latency advantage.

The existing C++, Java, Rust, Python and Ruby study drivers received the same files on the same Apple M1 Pro. Each language ran under the shared timing lock with a fresh discarded warm-up per case and five measured input shuffles. Each timed output passed its harness's full element-for-element comparison. The C++ panel contained 14 total methods, Java 12, Rust 10, Python 14 and Ruby 10, giving 900 timed calls. Allocation, fallback and writing the output are inside the original timing windows. Python and Ruby compare ordinary list/Array round trips with those container types and report typed-only baselines separately. The matched baseline in each table row is selected among the noncandidate methods for that language. The short Java replay has limited JVM warm-up. Ratios are descriptive measurements on one host.

## Reproduce

Use the same language environments and build commands documented in the five [original language panels](../../../../exact-slot-sort). In particular, build a C++ benchmark executable, the Rust release sort-study executable, and the Java Benchmark classes with the pinned fastutil jar. Python requires NumPy and Ruby requires the Numo and CSV gems. Provide the finished binaries to run.py and use a scratch directory to store generated inputs and repeat measurements. Run from this directory.

```sh
scratch=$(mktemp -d)
python3 generate.py "$scratch/fixtures"
cmp fixture-manifest.csv "$scratch/fixtures/manifest.csv"
cmp geometry.csv "$scratch/fixtures/geometry.csv"
python3 run.py --fixtures "$scratch/fixtures" --output "$scratch/raw" \
  --cpp /path/to/cpp/bench --rust /path/to/sort-study \
  --java /path/to/java --classpath "/path/to/classes:/path/to/fastutil.jar" \
  --python /path/to/python-with-numpy --ruby /path/to/ruby-with-numo
python3 summarize.py "$scratch/raw" "$scratch/summary"
```

All raw measured calls are in [raw](raw). [Method summary](method-summary.csv) includes every candidate and comparator, and [route counts](route-counts.csv) reports the observed fractions. [Geometry](geometry.csv) and the [fixture manifest](fixture-manifest.csv) include all six repetitions and pin each generated file; the omissions are additionally hashed independently from input order. The generator validates the archived timestamp sample's SHA-256 and uses independent SHA-256-derived deterministic seeds for cell omissions, residual jitter and shuffling. [UCI dataset](https://doi.org/10.24432/C58K54)
