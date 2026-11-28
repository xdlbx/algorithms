# PeakPairProfile for Java

## Overview and API

Pass a long array sorted in unsigned ascending order and a nonzero unsigned width. Java represents the upper half of the uint64 domain as negative long values. Use `Long.toUnsignedString` when printing an unsigned count. The result stores consecutive peak/count pairs in ascending peak order. Each phase count is an unsigned 64-bit word. An empty array returns the pair (0, width). The implementation uses a sampled lower bound on peak occupancy and inspects the neighboring aligned buckets identified by rank hits.

## Source usage

```java
import research.algorithms.intervals.PeakPairProfile;

long[] profile = PeakPairProfile.profile(new long[] {0, 1}, 4);
// {1, 1, 2, 3}: one phase has peak 1, three phases have peak 2.
```

## Local package usage

From this directory, Maven with JDK 17 or newer produces `target/peak-pair-profile-0.1.0.jar`. For a JDK-only build, package the class directly.

```sh
mvn package
mkdir -p build/classes
javac --release 17 -d build/classes PeakPairProfile.java
jar --create --file build/peak-pair-profile.jar -C build/classes .
```

## Tests

`mvn test` runs JUnit checks against a direct physical-bin oracle. The suite covers 51,149 input/width cases, integer values on both sides of the signed boundary, the maximum unsigned width, empty input, invalid parameters and a list of 1,048,576 keys. [Portable benchmark source and timing data](../python/benchmarks/native/)

## Version and registry

The source manifest is version 0.1.0. This implementation is available from the research checkout.

[Packaged-entry timing check against the frozen kernels](../../peak-pair-profile/python/benchmarks/native/package-check/)
