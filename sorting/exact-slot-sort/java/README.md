# Exact Slot Sort in Java

[![CC0 1.0 Universal for original work](../python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../python/paper/badges/native-platforms.svg)](../python/release/platforms/matrix.md#exact-slot-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On one million uniform PBBS keys on Apple M1 Pro, Exact Slot Sort was slower than counting sort with the known key bound (**59.58&nbsp;ms** versus **8.12&nbsp;ms**). [Tested implementation](../python/benchmarks/public-workloads/pbbs/src/JavaPorts.java) · [NIST counting sort](https://xlinux.nist.gov/dads/HTML/countingsort.html) · [Measured times](../python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

For a parallel file comparison, `ExactSlotSort.sort(keys)` can put the first differing byte of each consecutive aligned block back in file order. The offsets `[27, 3, 17, 12]` occupy four different 8-byte blocks and sort to `[3, 12, 17, 27]` by direct placement. [Why one offset per block helps](../README.md#what-problem-does-this-solve)

[Source example](#source-usage) · [Install from GitHub](#install-from-github) · [Study](../README.md) · [Paper](../Exact-Slot-Sort.pdf) · [Free reuse (CC0)](../../../README.md#reuse)

## Overview and API

On JDK 17+, `ExactSlotSort.sort(keys)` reorders a primitive `long[]` in unsigned order and returns the route taken. For signed order, XOR each key with `Long.MIN_VALUE` before and after sorting. Run the examples from this directory.

## Source usage

Compile the single source file and open JShell with the compiled package on its class path.

```sh
classes=$(mktemp -d)
javac --release 17 -d "$classes" ExactSlotSort.java
jshell --class-path "$classes"
```

```java
import research.algorithms.sorting.ExactSlotSort;
long[] keys = {-1L, 8L, 0L, 8L};
String route = ExactSlotSort.sort(keys);
if (!java.util.Arrays.equals(keys, new long[] {0, 8, 8, -1L})) throw new AssertionError();
```

### Install from GitHub

<details><summary>Maven · paste under <code>build/plugins</code> in your application's pom.xml</summary>

~~~xml
<plugin>
  <groupId>org.apache.maven.plugins</groupId><artifactId>maven-antrun-plugin</artifactId><version>3.2.0</version>
  <executions><execution><id>fetch-exact-slot-sort</id><phase>generate-sources</phase><goals><goal>run</goal></goals>
    <configuration><target>
      <mkdir dir="${project.build.directory}/generated-sources/github/exact-slot-sort"/>
      <get src="https://raw.githubusercontent.com/xdlbx/algorithms/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/sorting/exact-slot-sort/java/ExactSlotSort.java" dest="${project.build.directory}/generated-sources/github/exact-slot-sort/ExactSlotSort.java" skipexisting="true"/>
      <checksum file="${project.build.directory}/generated-sources/github/exact-slot-sort/ExactSlotSort.java" algorithm="SHA-256" property="ExactSlotSort.digest"/>
      <fail message="Unexpected ExactSlotSort source">
        <condition><not><equals arg1="${ExactSlotSort.digest}" arg2="2f33b6d757af971255c798b6c892adfa1583ddfab03e5e96952b6eb0cfb55942"/></not></condition>
      </fail>
    </target></configuration>
  </execution></executions>
</plugin>
<plugin>
  <groupId>org.codehaus.mojo</groupId><artifactId>build-helper-maven-plugin</artifactId><version>3.6.1</version>
  <executions><execution><id>compile-exact-slot-sort</id><phase>generate-sources</phase><goals><goal>add-source</goal></goals>
    <configuration><sources><source>${project.build.directory}/generated-sources/github/exact-slot-sort</source></sources></configuration>
  </execution></executions>
</plugin>
~~~

Run `mvn compile`. The build verifies the source file's SHA-256 before compiling it alongside your application.

</details>

<details><summary>Gradle · paste into build.gradle (Groovy) in a project with the Java plugin</summary>

~~~groovy
def githubSource = configurations.create("sourceForExactSlotSort") { transitive = false }
repositories {
    ivy {
        url = uri("https://raw.githubusercontent.com/xdlbx/algorithms")
        patternLayout { artifact("[revision]/sorting/exact-slot-sort/java/[artifact].[ext]") }
        metadataSources { artifact() }
        content { includeModule("github.xdlbx.algorithms", "ExactSlotSort") }
    }
}
dependencies {
    add(githubSource.name, "github.xdlbx.algorithms:ExactSlotSort:7d0fbc028d0c8607f3c45bdff8980532f45ac1fb@java")
}
def fetchExactSlotSort = tasks.register("fetchExactSlotSort", Copy) {
    from(githubSource)
    into(layout.buildDirectory.dir("generated/sources/github/exact-slot-sort"))
    rename { "ExactSlotSort.java" }
}
sourceSets.main.java.srcDir(fetchExactSlotSort)
~~~

Run `gradle compileJava`. Gradle resolves the pinned Java source as a dependency and adds it to the main source set.

</details>

[Pinned Java source](https://raw.githubusercontent.com/xdlbx/algorithms/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/sorting/exact-slot-sort/java/ExactSlotSort.java)

## Local package usage

<details>
<summary>Build the JAR and use it from Maven or JShell</summary>

Install the JAR into your local Maven repository, then use the dependency declaration in a Maven consumer project. The same Java import and method calls apply.

```sh
mvn install
```

```xml
<dependency>
  <groupId>research.algorithms</groupId>
  <artifactId>exact-slot-sort</artifactId>
  <version>0.1.0</version>
</dependency>
```

To try the packaged JAR directly, run `jshell --class-path target/exact-slot-sort-0.1.0.jar` and use the example above. The [Maven manifest](pom.xml) packages the dependency-free public class.

</details>

## Tests

Maven runs the JUnit Jupiter contract suite against the public API. It includes unsigned boundaries and independent oracle comparisons. Test dependencies have test scope.

```sh
mvn test
```

<details>
<summary>JaCoCo coverage and standalone checks</summary>

Run `mvn -Pcoverage verify` to measure JaCoCo line and branch coverage. [Production coverage and scope](benchmarks/coverage/README.md)

Run the checks from this directory.

```sh
classes=$(mktemp -d)
javac --release 17 -d "$classes" ExactSlotSort.java
java -cp "$classes" research.algorithms.sorting.ExactSlotSort
```

</details>

## Version and registry

Research source and local packages are available. [Qualification by language](../README.md#version-and-installation) · [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Benchmarks

The [shared Java sorting benchmark](benchmarks/README.md) describes the workload, controls, timing protocol and results.
