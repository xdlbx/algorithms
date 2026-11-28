# Phase Window Counter in Java

[Algorithm guide](../README.md) · [Research paper](../Phase-Window-Counter.pdf)

## Overview and API

Supply keys in ascending unsigned order. The function reads the input and returns the number of valid integer phases. Width must be positive and fit in an unsigned 64-bit word. Capacity must be a positive integer. A spacing-preserving integer translation can represent signed positions when translated endpoints fit in uint64. The width and result use unsigned long bit patterns. The capacity is a positive Java int. Use Long.toUnsignedString to print the result.

The examples use JDK 17 or newer. Run commands from this language directory.

## Source usage

Compile the single source file and open JShell with the compiled package on its class path.

```sh
classes=$(mktemp -d)
javac --release 17 -d "$classes" PhaseWindowCounter.java
jshell --class-path "$classes"
```

```java
import research.algorithms.intervals.PhaseWindowCounter;
long valid = PhaseWindowCounter.count(new long[] {0, 1}, 4, 1);
if (valid != 1) throw new AssertionError();
```

## Local package usage

Install the JAR into your local Maven repository, then use the dependency declaration in a Maven consumer project. The same Java import and method calls apply.

```sh
mvn install
```

```xml
<dependency>
  <groupId>research.algorithms</groupId>
  <artifactId>phase-window-counter</artifactId>
  <version>0.1.0</version>
</dependency>
```

To try the packaged JAR directly, run `jshell --class-path target/phase-window-counter-0.1.0.jar` and use the example above. The [Maven manifest](pom.xml) packages the dependency-free public class.

## Tests

Maven runs the JUnit Jupiter contract suite against the public API. It includes unsigned boundaries and independent oracle comparisons. Test dependencies have test scope.

```sh
mvn test
```

Run `mvn -Pcoverage verify` to measure JaCoCo line and branch coverage. [Production coverage and scope](../../../sorting/exact-slot-sort/java/benchmarks/coverage/README.md)

Run the checks from this directory.

```sh
classes=$(mktemp -d)
javac --release 17 -d "$classes" PhaseWindowCounter.java PhaseBench.java
java -cp "$classes" PhaseBench --check
```

## Version and registry

This port is available for source use and local packaging. Its public workload results did not qualify for a language release. Across eight public event queries, 0 met the paired rule in discovery and 0 in confirmation. No query passed both panels. [Evidence and raw measurements](../../phase-window-counter/python/benchmarks/public-workloads/)

## Benchmarks

`PhaseWindowCounter.count(long[] sorted, long width, int capacity)` accepts unsigned words encoded as Java longs. Print the result with `Long.toUnsignedString`. Width zero and nonpositive capacity are rejected. The implementation uses unsigned comparisons, unsigned remainders and subtraction over word bit patterns. Interval lengths fit an unsigned long.

The candidate intersects nonwrapping allowed phase intervals, then clips and merges the complementary gaps of wrapping intervals. All reported counts include phases 0 through width−1. Inputs must be sorted. A width of 2⁶⁴−1 is valid.

The sparse baseline integrates coverage events for every forbidden arc, including arcs that wrap. The dense baseline stores endpoint increments and decrements in an array of length width and computes their prefix sum. The bitset baseline intersects allowable phases by clearing forbidden bit ranges. Dense and bitset methods run for width ≤ 2²⁰. Direct enumeration tests actual bins for every phase for width ≤ 4096 and n·width ≤ 2,000,000. The independent key-occupancy sweep begins with the true occupied bins at phase zero. It sorts per-key crossing events, moves each key into the preceding bin at its event, and integrates valid phase intervals, without using the candidate’s pair constraint. All feasible baselines are timed within each shared-input block. [Klee’s interval-union problem](https://doi.org/10.1080/00029890.1977.11994336) · [Blelloch on prefix sums](https://www.cs.cmu.edu/afs/cs.cmu.edu/project/scandal/public/papers/CMU-CS-90-190.html)

All measurements used the same checksum-verified, sorted uint64 fixtures. One full set of rep-0 warmups precedes four measured rounds; case order within each round and method order within each case are deterministically shuffled. Each timed count is checked against the per-key occupancy oracle and the independent forbidden-arc sweep. Checks and file I/O occur outside timing. There are also 15,330 differential test calls over exhaustive zero-or-one adjacent gaps at lengths 0–8, capacities 1–3 and widths 1–10, plus 600 random cases and 28 boundary cases, covering widths up to the unsigned 64-bit maximum. The CSV's result column is an unsigned decimal count.

From the repository root, run with JDK 17 or newer. The recorded run used Amazon Corretto 25.0.5.1+2 on AArch64 with a 1 GiB heap. The Java bitset comparison uses the standard library’s range-clearing operation. [Java BitSet](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/BitSet.html)

```sh
study=intervals/phase-window-counter
build_dir=$(mktemp -d)
python3 "$study/python/benchmarks/fixtures/generate.py"
javac -d "$build_dir" "$study"/java/*.java
java -cp "$build_dir" PhaseBench --check
python3 sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py java -Xms1g -Xmx1g -cp "$build_dir" PhaseBench "$study/python/benchmarks/fixtures/generated/manifest.csv" > "$build_dir/replicate-phase-java.csv"
```
