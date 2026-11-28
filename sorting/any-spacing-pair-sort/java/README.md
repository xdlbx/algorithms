# Any-Spacing Pair Sort in Java

[![CC0 1.0 Universal for original work](../../exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../exact-slot-sort/python/paper/badges/native-platforms.svg)](../../exact-slot-sort/python/release/platforms/matrix.md#any-spacing-pair-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only. This implementation was slower on the public benchmark.** For one million uniform CMU PBBS integer keys on an Apple M1 Pro, Any-Spacing Pair Sort took **59.19 ms**. The fastest method tested was counting sort with the known key bound at **8.12 ms**. [Tested implementation](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/src/JavaPorts.java) · [NIST counting sort](https://xlinux.nist.gov/dads/HTML/countingsort.html) · [Measured times](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

To order survey locations collected one per five-metre section, `AnySpacingPairSort.sort(keys)` can use narrower power-of-two buckets. The distances `[15, 8, 22, 0, 11]` contain one pair on the fitted grid and sort to `[0, 8, 11, 15, 22]`. [Why the fitted 4-metre buckets work](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

[Algorithm guide](../README.md) · [Research paper](../Any-Spacing-Pair-Sort.pdf)

## Overview and API

Use a primitive long array whose bit patterns encode unsigned 64-bit keys. The method reorders the original array and returns the selected route. To encode signed long order, XOR each key with Long.MIN_VALUE. Apply the same XOR to decode each sorted word.

The examples use JDK 17 or newer. Run commands from this language directory.

## Source usage

Compile the single source file and open JShell with the compiled package on its class path.

```sh
classes=$(mktemp -d)
javac --release 17 -d "$classes" AnySpacingPairSort.java
jshell --class-path "$classes"
```

```java
import research.algorithms.sorting.AnySpacingPairSort;
long[] keys = {-1L, 8L, 0L, 8L};
String route = AnySpacingPairSort.sort(keys);
if (!java.util.Arrays.equals(keys, new long[] {0, 8, 8, -1L})) throw new AssertionError();
```

### Install from GitHub

For an experiment on **JDK 17+**, Maven or Gradle can fetch this single dependency-free Java class at a fixed Git commit during a consumer build. This is a research port. The two configurations below use the public repository directly. The coordinates in the Gradle example are local to its GitHub resolver.

<details><summary>Maven · paste under <code>build/plugins</code> in your application's pom.xml</summary>

~~~xml
<plugin>
  <groupId>org.apache.maven.plugins</groupId><artifactId>maven-antrun-plugin</artifactId><version>3.2.0</version>
  <executions><execution><id>fetch-any-spacing-pair-sort</id><phase>generate-sources</phase><goals><goal>run</goal></goals>
    <configuration><target>
      <mkdir dir="${project.build.directory}/generated-sources/github/any-spacing-pair-sort"/>
      <get src="https://raw.githubusercontent.com/xdlbx/algorithms/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/sorting/any-spacing-pair-sort/java/AnySpacingPairSort.java" dest="${project.build.directory}/generated-sources/github/any-spacing-pair-sort/AnySpacingPairSort.java" skipexisting="true"/>
      <checksum file="${project.build.directory}/generated-sources/github/any-spacing-pair-sort/AnySpacingPairSort.java" algorithm="SHA-256" property="AnySpacingPairSort.digest"/>
      <fail message="Unexpected AnySpacingPairSort source">
        <condition><not><equals arg1="${AnySpacingPairSort.digest}" arg2="69a3a909c264adc129e48fa03c3beedecd6295b69932eeee64711fca192dd2a1"/></not></condition>
      </fail>
    </target></configuration>
  </execution></executions>
</plugin>
<plugin>
  <groupId>org.codehaus.mojo</groupId><artifactId>build-helper-maven-plugin</artifactId><version>3.6.1</version>
  <executions><execution><id>compile-any-spacing-pair-sort</id><phase>generate-sources</phase><goals><goal>add-source</goal></goals>
    <configuration><sources><source>${project.build.directory}/generated-sources/github/any-spacing-pair-sort</source></sources></configuration>
  </execution></executions>
</plugin>
~~~

Run `mvn compile`. The build verifies the source file's SHA-256 before compiling it alongside your application.

</details>

<details><summary>Gradle · paste into build.gradle (Groovy) in a project with the Java plugin</summary>

~~~groovy
def githubSource = configurations.create("sourceForAnySpacingPairSort") { transitive = false }
repositories {
    ivy {
        url = uri("https://raw.githubusercontent.com/xdlbx/algorithms")
        patternLayout { artifact("[revision]/sorting/any-spacing-pair-sort/java/[artifact].[ext]") }
        metadataSources { artifact() }
        content { includeModule("github.xdlbx.algorithms", "AnySpacingPairSort") }
    }
}
dependencies {
    add(githubSource.name, "github.xdlbx.algorithms:AnySpacingPairSort:7d0fbc028d0c8607f3c45bdff8980532f45ac1fb@java")
}
def fetchAnySpacingPairSort = tasks.register("fetchAnySpacingPairSort", Copy) {
    from(githubSource)
    into(layout.buildDirectory.dir("generated/sources/github/any-spacing-pair-sort"))
    rename { "AnySpacingPairSort.java" }
}
sourceSets.main.java.srcDir(fetchAnySpacingPairSort)
~~~

Run `gradle compileJava`. Gradle resolves the pinned Java source as a dependency and adds it to the main source set.

</details>

The import and API in the source example above are the same in both builds. [Pinned Java source](https://raw.githubusercontent.com/xdlbx/algorithms/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/sorting/any-spacing-pair-sort/java/AnySpacingPairSort.java)

## Local package usage

Install the JAR into your local Maven repository, then use the dependency declaration in a Maven consumer project. The same Java import and method calls apply.

```sh
mvn install
```

```xml
<dependency>
  <groupId>research.algorithms</groupId>
  <artifactId>any-spacing-pair-sort</artifactId>
  <version>0.1.1</version>
</dependency>
```

To try the packaged JAR directly, run `jshell --class-path target/any-spacing-pair-sort-0.1.1.jar` and use the example above. The [Maven manifest](pom.xml) packages the dependency-free public class.

## Tests

Maven runs the JUnit Jupiter contract suite against the public API. It includes unsigned boundaries and independent oracle comparisons. Test dependencies have test scope.

```sh
mvn test
```

Run `mvn -Pcoverage verify` to measure JaCoCo line and branch coverage. [Production coverage and scope](../../exact-slot-sort/java/benchmarks/coverage/README.md)

Run the checks from this directory.

```sh
classes=$(mktemp -d)
javac --release 17 -d "$classes" AnySpacingPairSort.java
java -cp "$classes" research.algorithms.sorting.AnySpacingPairSort
```

## Version and registry

This implementation is available from this repository for source use and local packaging. Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.137x. The public benchmark missed the 10% saving. [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Benchmarks

The [shared Java sorting benchmark](../../exact-slot-sort/java/benchmarks/README.md) describes the workload, controls, timing protocol and results.
