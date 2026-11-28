# Phase Window Counter in Java

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#phase-window-counter)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On the first held-out month of the UCI household-meter study (256 readings, 61-second bins, capacity one), Phase Window took 29.13 µs per query. The fastest tested alternative on that month, the Anchor Mask Counter, took 0.397 µs. None of the eight public query settings qualified in Java.
>
> [Anchor mask counter code](../../anchor-mask-counter/java/AnchorMaskCounter.java#L33) · [Timings](../python/benchmarks/public-workloads/results/paired.csv) · [All eight settings](../python/benchmarks/public-workloads/results/summary.csv)
<!-- /performance-verdict -->

For a meter report with a per-bin cap, this function counts how many clock offsets work across all recorded readings. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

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

### Install from GitHub

For an experiment on **JDK 17+**, Maven or Gradle can fetch this single dependency-free Java class at a fixed Git commit during a consumer build. This is a research port. The two configurations below use the public repository directly. The coordinates in the Gradle example are local to its GitHub resolver.

<details><summary>Maven · paste under <code>build/plugins</code> in your application's pom.xml</summary>

~~~xml
<plugin>
  <groupId>org.apache.maven.plugins</groupId><artifactId>maven-antrun-plugin</artifactId><version>3.2.0</version>
  <executions><execution><id>fetch-phase-window-counter</id><phase>generate-sources</phase><goals><goal>run</goal></goals>
    <configuration><target>
      <mkdir dir="${project.build.directory}/generated-sources/github/phase-window-counter"/>
      <get src="https://raw.githubusercontent.com/xdlbx/algorithms/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/intervals/phase-window-counter/java/PhaseWindowCounter.java" dest="${project.build.directory}/generated-sources/github/phase-window-counter/PhaseWindowCounter.java" skipexisting="true"/>
      <checksum file="${project.build.directory}/generated-sources/github/phase-window-counter/PhaseWindowCounter.java" algorithm="SHA-256" property="PhaseWindowCounter.digest"/>
      <fail message="Unexpected PhaseWindowCounter source">
        <condition><not><equals arg1="${PhaseWindowCounter.digest}" arg2="879515f5414e82a30f304fa76b1356475b7060acd9a4da32b7422c0cd036e3c0"/></not></condition>
      </fail>
    </target></configuration>
  </execution></executions>
</plugin>
<plugin>
  <groupId>org.codehaus.mojo</groupId><artifactId>build-helper-maven-plugin</artifactId><version>3.6.1</version>
  <executions><execution><id>compile-phase-window-counter</id><phase>generate-sources</phase><goals><goal>add-source</goal></goals>
    <configuration><sources><source>${project.build.directory}/generated-sources/github/phase-window-counter</source></sources></configuration>
  </execution></executions>
</plugin>
~~~

Run `mvn compile`. The build verifies the source file's SHA-256 before compiling it alongside your application.

</details>

<details><summary>Gradle · paste into build.gradle (Groovy) in a project with the Java plugin</summary>

~~~groovy
def githubSource = configurations.create("sourceForPhaseWindowCounter") { transitive = false }
repositories {
    ivy {
        url = uri("https://raw.githubusercontent.com/xdlbx/algorithms")
        patternLayout { artifact("[revision]/intervals/phase-window-counter/java/[artifact].[ext]") }
        metadataSources { artifact() }
        content { includeModule("github.xdlbx.algorithms", "PhaseWindowCounter") }
    }
}
dependencies {
    add(githubSource.name, "github.xdlbx.algorithms:PhaseWindowCounter:7d0fbc028d0c8607f3c45bdff8980532f45ac1fb@java")
}
def fetchPhaseWindowCounter = tasks.register("fetchPhaseWindowCounter", Copy) {
    from(githubSource)
    into(layout.buildDirectory.dir("generated/sources/github/phase-window-counter"))
    rename { "PhaseWindowCounter.java" }
}
sourceSets.main.java.srcDir(fetchPhaseWindowCounter)
~~~

Run `gradle compileJava`. Gradle resolves the pinned Java source as a dependency and adds it to the main source set.

</details>

The import and API in the source example above are the same in both builds. [Pinned Java source](https://raw.githubusercontent.com/xdlbx/algorithms/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/intervals/phase-window-counter/java/PhaseWindowCounter.java)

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
