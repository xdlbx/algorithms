# CadenceFoldCounter for Java

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#cadence-fold-counter)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** Across eight held-out PhysioNet ECG records (2,048 beats, width 1,280 ticks, capacity 15), the paired median was 1.016× the fastest alternative’s time in worker A. On the second record, the bitset counter was fastest and Java Cadence Fold took 1.53× its time.
>
> [Bitset counter code](../../phase-window-counter/java/PhaseBench.java#L87) · [Timings](../python/benchmarks/native/heldout/pairs.csv)
<!-- /performance-verdict -->

For a periodic event log, this counter measures how many reporting-grid offsets keep every bin within a chosen capacity. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

## Overview and API

Pass a long array sorted in unsigned ascending order and a nonzero unsigned width. Java represents the upper half of the uint64 domain as negative long values. Use `Long.toUnsignedString` when printing an unsigned count. The result counts grid phases in which each bin holds at most the positive capacity. For an empty array the result equals the width. A chain of neighboring observations at index distance capacity contributes a single forbidden arc while its gaps stay at most the width.

## Source usage

```java
import research.algorithms.intervals.CadenceFoldCounter;

long count = CadenceFoldCounter.count(new long[] {0, 1}, 4, 1);
// Exactly one phase separates these two timestamps.
```

### Install from GitHub

For an experiment on **JDK 17+**, Maven or Gradle can fetch this single dependency-free Java class at a fixed Git commit during a consumer build. This is a research port. The two configurations below use the public repository directly. The coordinates in the Gradle example are local to its GitHub resolver.

<details><summary>Maven · paste under <code>build/plugins</code> in your application's pom.xml</summary>

~~~xml
<plugin>
  <groupId>org.apache.maven.plugins</groupId><artifactId>maven-antrun-plugin</artifactId><version>3.2.0</version>
  <executions><execution><id>fetch-cadence-fold-counter</id><phase>generate-sources</phase><goals><goal>run</goal></goals>
    <configuration><target>
      <mkdir dir="${project.build.directory}/generated-sources/github/cadence-fold-counter"/>
      <get src="https://raw.githubusercontent.com/xdlbx/algorithms/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/intervals/cadence-fold-counter/java/CadenceFoldCounter.java" dest="${project.build.directory}/generated-sources/github/cadence-fold-counter/CadenceFoldCounter.java" skipexisting="true"/>
      <checksum file="${project.build.directory}/generated-sources/github/cadence-fold-counter/CadenceFoldCounter.java" algorithm="SHA-256" property="CadenceFoldCounter.digest"/>
      <fail message="Unexpected CadenceFoldCounter source">
        <condition><not><equals arg1="${CadenceFoldCounter.digest}" arg2="c56cad70f3bac6b2d43ecbb0bd1e4964c3309f51c9d5471b9408ca0992840897"/></not></condition>
      </fail>
    </target></configuration>
  </execution></executions>
</plugin>
<plugin>
  <groupId>org.codehaus.mojo</groupId><artifactId>build-helper-maven-plugin</artifactId><version>3.6.1</version>
  <executions><execution><id>compile-cadence-fold-counter</id><phase>generate-sources</phase><goals><goal>add-source</goal></goals>
    <configuration><sources><source>${project.build.directory}/generated-sources/github/cadence-fold-counter</source></sources></configuration>
  </execution></executions>
</plugin>
~~~

Run `mvn compile`. The build verifies the source file's SHA-256 before compiling it alongside your application.

</details>

<details><summary>Gradle · paste into build.gradle (Groovy) in a project with the Java plugin</summary>

~~~groovy
def githubSource = configurations.create("sourceForCadenceFoldCounter") { transitive = false }
repositories {
    ivy {
        url = uri("https://raw.githubusercontent.com/xdlbx/algorithms")
        patternLayout { artifact("[revision]/intervals/cadence-fold-counter/java/[artifact].[ext]") }
        metadataSources { artifact() }
        content { includeModule("github.xdlbx.algorithms", "CadenceFoldCounter") }
    }
}
dependencies {
    add(githubSource.name, "github.xdlbx.algorithms:CadenceFoldCounter:7d0fbc028d0c8607f3c45bdff8980532f45ac1fb@java")
}
def fetchCadenceFoldCounter = tasks.register("fetchCadenceFoldCounter", Copy) {
    from(githubSource)
    into(layout.buildDirectory.dir("generated/sources/github/cadence-fold-counter"))
    rename { "CadenceFoldCounter.java" }
}
sourceSets.main.java.srcDir(fetchCadenceFoldCounter)
~~~

Run `gradle compileJava`. Gradle resolves the pinned Java source as a dependency and adds it to the main source set.

</details>

The import and API in the source example above are the same in both builds. [Pinned Java source](https://raw.githubusercontent.com/xdlbx/algorithms/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/intervals/cadence-fold-counter/java/CadenceFoldCounter.java)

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
