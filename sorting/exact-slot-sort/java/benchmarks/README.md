# Java sorting benchmarks

[Algorithm guide](../../README.md) · [Java implementation](../README.md) · [Research paper](../../Exact-Slot-Sort.pdf)

## Overview

The suite compares the five candidate implementations and the Java controls on the same unsigned 64-bit fixtures.

## Reproduce

From the repository root, generate the shared fixtures and build with a JDK (tested with Amazon Corretto 25.0.5.1+2, AArch64). The candidate classes have no external dependency. The shared harness uses fastutil 8.5.16 for its independent primitive radix competitor. The following shell commands use a temporary directory for the downloaded jar and classes.

```sh
python3 sorting/exact-slot-sort/python/benchmarks/fixtures/generate.py
build_dir=$(mktemp -d)
jar_path="$build_dir/fastutil.jar"
curl -fL https://repo.maven.apache.org/maven2/it/unimi/dsi/fastutil/8.5.16/fastutil-8.5.16.jar -o "$jar_path"
echo "317a1c26252da2c6f5cb32454e2995f6b93940f09c6642969a330c6b9ff67342  $jar_path" | shasum -a 256 -c -
javac -cp "$jar_path" -d "$build_dir" sorting/*/java/*.java sorting/exact-slot-sort/java/benchmarks/*.java
java -cp "$build_dir:$jar_path" RouteChecks
java -cp "$build_dir:$jar_path" Benchmark --check
python3 sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py java -Xms1g -Xmx1g -cp "$build_dir:$jar_path" Benchmark sorting/exact-slot-sort/python/benchmarks/fixtures/generated/manifest.csv > "$build_dir/replicate-java.csv"
```

## Methods and verification

Each candidate also supports a standalone smoke test, for example `java -cp "$build_dir" research.algorithms.sorting.ExactSlotSort` after compiling above. Each long encodes an unsigned 64-bit key. The class sorts its input array in place and returns its observed route. Pair tables use segmented storage if a logical table would exceed the maximum Java array index.

The recorded run used one JVM and a 1 GiB heap. The candidate fallback and the JDK sequential and parallel comparison-sort baselines convert unsigned order by XORing the sign bit, sorting, and reversing the transform. All three operations are timed. An additional JDK baseline sorts signed words and rotates the negative and nonnegative runs only when both occur. The parallel implementation uses the JVM's common pool. Fastutil radix likewise times its sign conversion. The native-order byte-LSD sort skips constant digits. Compressed counting removes shared low bits and caps the histogram at four times input length. The matched bucket baseline uses the strict candidate's grid, a histogram, and a comparison sort per non-singleton bucket. [JDK Arrays](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/Arrays.html) · [fastutil LongArrays](https://fastutil.di.unimi.it/docs/it/unimi/dsi/fastutil/longs/LongArrays.html)

Input decoding, SHA-256 validation, cloning and reference sorting run outside the timer. Each method sorts the identical array within a block. The harness deterministically shuffles fixture order within each repetition and method order within each block. All rep-0 cases warm up the JVM first. Each later case gets one call per method, including scratch allocations and copy-back. Collections and JIT compilation can affect these timings. Each timed result passed full element-wise validation.

## Recorded results

[Raw timing rows](timings.csv) identify the fixture, repetition, method, elapsed nanoseconds and route.

The saved CSV comprises 2,640 measured calls across 220 input arrays. The independent BigInteger route tests cover 5,861 arrays: exhaustive lengths zero through six over four values, plus 400 seeded mixed-sign and stratified arrays.

The saved CSV and the harness use the original method IDs.

| CSV method | Algorithm folder |
| --- | --- |
| `dyadic-strict` | `exact-slot-sort` |
| `dyadic-one-spill` | `one-spill-sort` |
| `dyadic-pair-buckets` | `twin-bucket-sort` |
| `spacing-pair-sort` | `any-spacing-pair-sort` |
| `mean-width-pair-sort` | `mean-width-pair-sort` |
