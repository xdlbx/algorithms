# Rank Raster Profile in Java

## Overview and API

Return a histogram of peak load versus the number of clock origins, in increasing peak order. Supply sorted unsigned 64-bit event ticks and a positive unsigned width. Equal coordinates are distinct events.

## Source usage

```java
import research.algorithms.intervals.RankRasterProfile;
long[] ticks = {0, 0, 1, 3};
var result = RankRasterProfile.profile(ticks, 3);
```

## Local package usage

Run `mvn package` on JDK 17 or later. Pass `target/rank-raster-profile-0.1.0.jar` on the classpath of your application.

## Tests

```sh
mvn test
```

## Measured behavior

The February training panel selected the plain Java SE rank-maximum kernel. On the held-out April and November taxi dates, dedicated fixed four-stream and eight-stream histograms matched or beat it on individual inputs at every width. The Java source remains a research implementation. Java 17 consumers do not need an incubating module. The separate benchmark uses the JDK 25 Vector API for additional controls. [Both timed panels](../python/benchmarks/native/)

## Version and registry

[Current qualification and installation](../README.md#version-and-installation). Pin the release tag where listed or the full source commit for a research revision.
