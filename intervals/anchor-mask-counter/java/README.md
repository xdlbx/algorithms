# Anchor Mask Counter in Java

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#anchor-mask-counter)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On the UCI meter’s 61-second grid at capacity one, Java Anchor Mask saved 41.1% and 30.6% at the two paired medians. It beat the fastest alternative in five of six discovery months and six of six confirmation months. Both follow-up JVMs lost January 2009. On the first confirmation month, Anchor Mask took 0.397 µs and the dense difference array took 0.628 µs.
>
> [Dense difference array code](../../phase-window-counter/java/PhaseBench.java#L65) · [Timings](../../phase-window-counter/python/benchmarks/public-workloads/results/paired.csv) · [All eight settings](../../phase-window-counter/python/benchmarks/public-workloads/results/summary.csv) · [Fresh JVMs and months](../../phase-window-counter/python/benchmarks/public-workloads/near-wins/README.md)
<!-- /performance-verdict -->

For a batch processor with bursty arrivals, this function counts clock offsets that keep every fixed-width batch within capacity. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

[Algorithm guide](../README.md) · [Research paper](../Anchor-Mask-Counter.pdf)

## Overview and API

Supply keys in ascending unsigned order. The function reads the input and returns the number of valid integer phases. Width must be positive and fit in an unsigned 64-bit word. Capacity must be a positive integer. A spacing-preserving integer translation can represent signed positions when translated endpoints fit in uint64. The width and result use unsigned long bit patterns. The capacity is a positive Java int. Use Long.toUnsignedString to print the result.

The examples use JDK 17 or newer. Run commands from this language directory.

For widths up to 64, a single word represents all phases. For larger widths, the first positive gap of at most 64 between coordinates separated by the capacity anchors the mask. Constraints intersect the live bits after circular rotation. While seeking the first short gap, the same pass intersects all broad nonwrapping intervals and returns zero as soon as they disagree. If the scan finds no witness and saw no wrapping constraint, it returns the surviving window length immediately. Otherwise it merges the clipped wrapping exclusions in a second pass. Equal coordinates c positions apart imply that the count is zero.

## Source usage

Compile the single source file and open JShell with the compiled package on its class path.

```sh
classes=$(mktemp -d)
javac --release 17 -d "$classes" AnchorMaskCounter.java
jshell --class-path "$classes"
```

```java
import research.algorithms.intervals.AnchorMaskCounter;
long valid = AnchorMaskCounter.count(new long[] {0, 1}, 4, 1);
if (valid != 1) throw new AssertionError();
```

### Install from GitHub

For an experiment on **JDK 17+**, Maven or Gradle can fetch this single dependency-free Java class at a fixed Git commit during a consumer build. This is a research port. The two configurations below use the public repository directly. The coordinates in the Gradle example are local to its GitHub resolver.

<details><summary>Maven · paste under <code>build/plugins</code> in your application's pom.xml</summary>

~~~xml
<plugin>
  <groupId>org.apache.maven.plugins</groupId><artifactId>maven-antrun-plugin</artifactId><version>3.2.0</version>
  <executions><execution><id>fetch-anchor-mask-counter</id><phase>generate-sources</phase><goals><goal>run</goal></goals>
    <configuration><target>
      <mkdir dir="${project.build.directory}/generated-sources/github/anchor-mask-counter"/>
      <get src="https://raw.githubusercontent.com/xdlbx/algorithms/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/intervals/anchor-mask-counter/java/AnchorMaskCounter.java" dest="${project.build.directory}/generated-sources/github/anchor-mask-counter/AnchorMaskCounter.java" skipexisting="true"/>
      <checksum file="${project.build.directory}/generated-sources/github/anchor-mask-counter/AnchorMaskCounter.java" algorithm="SHA-256" property="AnchorMaskCounter.digest"/>
      <fail message="Unexpected AnchorMaskCounter source">
        <condition><not><equals arg1="${AnchorMaskCounter.digest}" arg2="57022795ddef2667b478a8799a1ddb18b54aeec0750f8faed7fcca223473dcef"/></not></condition>
      </fail>
    </target></configuration>
  </execution></executions>
</plugin>
<plugin>
  <groupId>org.codehaus.mojo</groupId><artifactId>build-helper-maven-plugin</artifactId><version>3.6.1</version>
  <executions><execution><id>compile-anchor-mask-counter</id><phase>generate-sources</phase><goals><goal>add-source</goal></goals>
    <configuration><sources><source>${project.build.directory}/generated-sources/github/anchor-mask-counter</source></sources></configuration>
  </execution></executions>
</plugin>
~~~

Run `mvn compile`. The build verifies the source file's SHA-256 before compiling it alongside your application.

</details>

<details><summary>Gradle · paste into build.gradle (Groovy) in a project with the Java plugin</summary>

~~~groovy
def githubSource = configurations.create("sourceForAnchorMaskCounter") { transitive = false }
repositories {
    ivy {
        url = uri("https://raw.githubusercontent.com/xdlbx/algorithms")
        patternLayout { artifact("[revision]/intervals/anchor-mask-counter/java/[artifact].[ext]") }
        metadataSources { artifact() }
        content { includeModule("github.xdlbx.algorithms", "AnchorMaskCounter") }
    }
}
dependencies {
    add(githubSource.name, "github.xdlbx.algorithms:AnchorMaskCounter:7d0fbc028d0c8607f3c45bdff8980532f45ac1fb@java")
}
def fetchAnchorMaskCounter = tasks.register("fetchAnchorMaskCounter", Copy) {
    from(githubSource)
    into(layout.buildDirectory.dir("generated/sources/github/anchor-mask-counter"))
    rename { "AnchorMaskCounter.java" }
}
sourceSets.main.java.srcDir(fetchAnchorMaskCounter)
~~~

Run `gradle compileJava`. Gradle resolves the pinned Java source as a dependency and adds it to the main source set.

</details>

The import and API in the source example above are the same in both builds. [Pinned Java source](https://raw.githubusercontent.com/xdlbx/algorithms/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/intervals/anchor-mask-counter/java/AnchorMaskCounter.java)

## Local package usage

Install the JAR into your local Maven repository, then use the dependency declaration in a Maven consumer project. The same Java import and method calls apply.

```sh
mvn install
```

```xml
<dependency>
  <groupId>research.algorithms</groupId>
  <artifactId>anchor-mask-counter</artifactId>
  <version>0.1.1</version>
</dependency>
```

To try the packaged JAR directly, run `jshell --class-path target/anchor-mask-counter-0.1.1.jar` and use the example above. The [Maven manifest](pom.xml) packages the dependency-free public class.

## Tests

Maven runs the JUnit Jupiter contract suite against the public API. It includes unsigned boundaries and independent oracle comparisons. Test dependencies have test scope.

```sh
mvn test
```

Run `mvn -Pcoverage verify` to measure JaCoCo line and branch coverage. [Production coverage and scope](../../../sorting/exact-slot-sort/java/benchmarks/coverage/README.md)

Run the checks from this directory.

```sh
classes=$(mktemp -d)
javac --release 17 -d "$classes" AnchorMaskCounter.java AnchorMaskCounterTest.java
java -cp "$classes" AnchorMaskCounterTest
```

The differential suite performs 12,760 comparisons with an independent bin-occupancy oracle. It includes duplicate keys, positive witness gaps of 1, 63, 64 and 65, unsigned extremes, and invalid parameters.

## Version and registry

This port is available for source use and local packaging. Its public workload results did not qualify for a language release. The warmed JVM saved 41.1% and 30.6% on 61s meter bins, with 5/6 and 6/6 winning months. No public query passed both panels. [Evidence and raw measurements](../../phase-window-counter/python/benchmarks/public-workloads/)

## Benchmarks

See the [shared benchmark and reproduction guide](../python/benchmarks/README.md) for the timed controls, input families and validation protocol.
