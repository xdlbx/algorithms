# PeakPairProfile for Java

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#peak-pair-profile)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** For 32,768 NYC yellow-taxi pickups per date on a 300-second grid, the static histogram finished first on all eight held-out dates in one worker. Java Peak Pair took 3.21× its time at the paired median. Use the static histogram as the starting comparison for this workload.
>
> [Static histogram code](../python/benchmarks/native/Peak.java#L109) · [Timings](../python/benchmarks/native/results/summary.csv)
<!-- /performance-verdict -->

For a reporting dashboard, each returned pair gives a busiest-bin count and the number of clock offsets that produced it in the observed data. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

## Overview and API

Pass a long array sorted in unsigned ascending order and a nonzero unsigned width. Java represents the upper half of the uint64 domain as negative long values. Use `Long.toUnsignedString` when printing an unsigned count. The result stores consecutive peak/count pairs in ascending peak order. Each phase count is an unsigned 64-bit word. An empty array returns the pair (0, width). The implementation uses a sampled lower bound on peak occupancy and inspects the neighboring aligned buckets identified by rank hits.

## Source usage

```java
import research.algorithms.intervals.PeakPairProfile;

long[] profile = PeakPairProfile.profile(new long[] {0, 1}, 4);
// {1, 1, 2, 3}: one phase has peak 1, three phases have peak 2.
```

### Install from GitHub

For an experiment on **JDK 17+**, Maven or Gradle can fetch this single dependency-free Java class at a fixed Git commit during a consumer build. This is a research port. The two configurations below use the public repository directly. The coordinates in the Gradle example are local to its GitHub resolver.

<details><summary>Maven · paste under <code>build/plugins</code> in your application's pom.xml</summary>

~~~xml
<plugin>
  <groupId>org.apache.maven.plugins</groupId><artifactId>maven-antrun-plugin</artifactId><version>3.2.0</version>
  <executions><execution><id>fetch-peak-pair-profile</id><phase>generate-sources</phase><goals><goal>run</goal></goals>
    <configuration><target>
      <mkdir dir="${project.build.directory}/generated-sources/github/peak-pair-profile"/>
      <get src="https://raw.githubusercontent.com/xdlbx/algorithms/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/intervals/peak-pair-profile/java/PeakPairProfile.java" dest="${project.build.directory}/generated-sources/github/peak-pair-profile/PeakPairProfile.java" skipexisting="true"/>
      <checksum file="${project.build.directory}/generated-sources/github/peak-pair-profile/PeakPairProfile.java" algorithm="SHA-256" property="PeakPairProfile.digest"/>
      <fail message="Unexpected PeakPairProfile source">
        <condition><not><equals arg1="${PeakPairProfile.digest}" arg2="ba2a922fd2986acff7c31f1907c2df351000a43d98370b6563c4121a1c90a85e"/></not></condition>
      </fail>
    </target></configuration>
  </execution></executions>
</plugin>
<plugin>
  <groupId>org.codehaus.mojo</groupId><artifactId>build-helper-maven-plugin</artifactId><version>3.6.1</version>
  <executions><execution><id>compile-peak-pair-profile</id><phase>generate-sources</phase><goals><goal>add-source</goal></goals>
    <configuration><sources><source>${project.build.directory}/generated-sources/github/peak-pair-profile</source></sources></configuration>
  </execution></executions>
</plugin>
~~~

Run `mvn compile`. The build verifies the source file's SHA-256 before compiling it alongside your application.

</details>

<details><summary>Gradle · paste into build.gradle (Groovy) in a project with the Java plugin</summary>

~~~groovy
def githubSource = configurations.create("sourceForPeakPairProfile") { transitive = false }
repositories {
    ivy {
        url = uri("https://raw.githubusercontent.com/xdlbx/algorithms")
        patternLayout { artifact("[revision]/intervals/peak-pair-profile/java/[artifact].[ext]") }
        metadataSources { artifact() }
        content { includeModule("github.xdlbx.algorithms", "PeakPairProfile") }
    }
}
dependencies {
    add(githubSource.name, "github.xdlbx.algorithms:PeakPairProfile:7d0fbc028d0c8607f3c45bdff8980532f45ac1fb@java")
}
def fetchPeakPairProfile = tasks.register("fetchPeakPairProfile", Copy) {
    from(githubSource)
    into(layout.buildDirectory.dir("generated/sources/github/peak-pair-profile"))
    rename { "PeakPairProfile.java" }
}
sourceSets.main.java.srcDir(fetchPeakPairProfile)
~~~

Run `gradle compileJava`. Gradle resolves the pinned Java source as a dependency and adds it to the main source set.

</details>

The import and API in the source example above are the same in both builds. [Pinned Java source](https://raw.githubusercontent.com/xdlbx/algorithms/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/intervals/peak-pair-profile/java/PeakPairProfile.java)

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
