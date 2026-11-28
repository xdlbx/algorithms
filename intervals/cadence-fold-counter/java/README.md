# CadenceFoldCounter for Java

## Overview and API

Pass a long array sorted in unsigned ascending order and a nonzero unsigned width. Java represents the upper half of the uint64 domain as negative long values. Use `Long.toUnsignedString` when printing an unsigned count. The result counts grid phases in which each bin holds at most the positive capacity. For an empty array the result equals the width. A chain of neighboring observations at index distance capacity contributes a single forbidden arc while its gaps stay at most the width.

## Source usage

```java
import research.algorithms.intervals.CadenceFoldCounter;

long count = CadenceFoldCounter.count(new long[] {0, 1}, 4, 1);
// Exactly one phase separates these two timestamps.
```

## Local package usage

From this directory, Maven with JDK 17 or newer produces `target/cadence-fold-counter-0.1.0.jar`. For a JDK-only build, package the class directly.

```sh
mvn package
mkdir -p build/classes
javac --release 17 -d build/classes CadenceFoldCounter.java
jar --create --file build/cadence-fold-counter.jar -C build/classes .
```

## Tests

`mvn test` runs JUnit checks against a direct physical-bin oracle. The suite covers 51,149 input/width cases, integer values on both sides of the signed boundary, the maximum unsigned width, empty input, invalid parameters and a list of 1,048,576 keys. [Portable benchmark source and timing data](../python/benchmarks/native/)

## Version and registry

The source manifest is version 0.1.0. This implementation is available from the research checkout.

[Packaged-entry timing check against the frozen kernels](../../peak-pair-profile/python/benchmarks/native/package-check/)
