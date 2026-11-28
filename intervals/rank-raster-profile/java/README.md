# Rank Raster Profile in Java

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#rank-raster-profile)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** Java Rank Raster’s early lead missed the release rule once the panel included hand-unrolled histograms. On 32,768 NYC yellow-taxi pickups per date at 300 seconds, worker A saved 0.75% at the paired median and won 5 of eight held-out dates. The four-stream histogram was the fastest alternative on seven dates.
>
> [Four-stream histogram code](../python/benchmarks/native/explicit-streams/Unrolled.java#L5) · [Timings](../python/benchmarks/native/explicit-streams/results/summary.csv)
<!-- /performance-verdict -->

For a burst report, each returned pair gives a busiest-bin count and the number of clock offsets that produced it in the observed data. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

## Overview and API

Return a histogram of peak load versus the number of clock origins, in increasing peak order. Supply sorted unsigned 64-bit event ticks and a positive unsigned width. Equal coordinates are distinct events.

## Source usage

```java
import research.algorithms.intervals.RankRasterProfile;
long[] ticks = {0, 0, 1, 3};
var result = RankRasterProfile.profile(ticks, 3);
```

### Install from GitHub

For an experiment on **JDK 17+**, Maven or Gradle can fetch this single dependency-free Java class at a fixed Git commit during a consumer build. This is a research port. The two configurations below use the public repository directly. The coordinates in the Gradle example are local to its GitHub resolver.

<details><summary>Maven · paste under <code>build/plugins</code> in your application's pom.xml</summary>

~~~xml
<plugin>
  <groupId>org.apache.maven.plugins</groupId><artifactId>maven-antrun-plugin</artifactId><version>3.2.0</version>
  <executions><execution><id>fetch-rank-raster-profile</id><phase>generate-sources</phase><goals><goal>run</goal></goals>
    <configuration><target>
      <mkdir dir="${project.build.directory}/generated-sources/github/rank-raster-profile"/>
      <get src="https://raw.githubusercontent.com/xdlbx/algorithms/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/intervals/rank-raster-profile/java/RankRasterProfile.java" dest="${project.build.directory}/generated-sources/github/rank-raster-profile/RankRasterProfile.java" skipexisting="true"/>
      <checksum file="${project.build.directory}/generated-sources/github/rank-raster-profile/RankRasterProfile.java" algorithm="SHA-256" property="RankRasterProfile.digest"/>
      <fail message="Unexpected RankRasterProfile source">
        <condition><not><equals arg1="${RankRasterProfile.digest}" arg2="2951ba4a7628e4fd0f683307560bdb382777e84d4d591ca1925aa6e5c51cdbf8"/></not></condition>
      </fail>
    </target></configuration>
  </execution></executions>
</plugin>
<plugin>
  <groupId>org.codehaus.mojo</groupId><artifactId>build-helper-maven-plugin</artifactId><version>3.6.1</version>
  <executions><execution><id>compile-rank-raster-profile</id><phase>generate-sources</phase><goals><goal>add-source</goal></goals>
    <configuration><sources><source>${project.build.directory}/generated-sources/github/rank-raster-profile</source></sources></configuration>
  </execution></executions>
</plugin>
~~~

Run `mvn compile`. The build verifies the source file's SHA-256 before compiling it alongside your application.

</details>

<details><summary>Gradle · paste into build.gradle (Groovy) in a project with the Java plugin</summary>

~~~groovy
def githubSource = configurations.create("sourceForRankRasterProfile") { transitive = false }
repositories {
    ivy {
        url = uri("https://raw.githubusercontent.com/xdlbx/algorithms")
        patternLayout { artifact("[revision]/intervals/rank-raster-profile/java/[artifact].[ext]") }
        metadataSources { artifact() }
        content { includeModule("github.xdlbx.algorithms", "RankRasterProfile") }
    }
}
dependencies {
    add(githubSource.name, "github.xdlbx.algorithms:RankRasterProfile:7d0fbc028d0c8607f3c45bdff8980532f45ac1fb@java")
}
def fetchRankRasterProfile = tasks.register("fetchRankRasterProfile", Copy) {
    from(githubSource)
    into(layout.buildDirectory.dir("generated/sources/github/rank-raster-profile"))
    rename { "RankRasterProfile.java" }
}
sourceSets.main.java.srcDir(fetchRankRasterProfile)
~~~

Run `gradle compileJava`. Gradle resolves the pinned Java source as a dependency and adds it to the main source set.

</details>

The import and API in the source example above are the same in both builds. [Pinned Java source](https://raw.githubusercontent.com/xdlbx/algorithms/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/intervals/rank-raster-profile/java/RankRasterProfile.java)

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
