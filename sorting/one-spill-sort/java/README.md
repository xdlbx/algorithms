# One-Spill Sort in Java

[![CC0 1.0 Universal for original work](../../exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../exact-slot-sort/python/paper/badges/native-platforms.svg)](../../exact-slot-sort/python/release/platforms/matrix.md#one-spill-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On one million uniform PBBS keys on Apple M1 Pro, One-Spill Sort was slower than counting sort with the known key bound (**59.02&nbsp;ms** versus **8.12&nbsp;ms**). [Tested implementation](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/src/JavaPorts.java) · [NIST counting sort](https://xlinux.nist.gov/dads/HTML/countingsort.html) · [Measured times](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

When a scheduled logger capture happens in the following interval, `OneSpillSort.sort(keys)` can still order the timestamps. On `[27, 3, 18, 17]` it skips the empty 8-tick interval and orders the crowded pair to produce `[3, 17, 18, 27]`. [How one delayed capture is repaired](../README.md#what-problem-does-this-solve)

[Source example](#source-usage) · [Install from GitHub](#install-from-github) · [Study](../README.md) · [Paper](../One-Spill-Sort.pdf) · [Free reuse (CC0)](../../../README.md#reuse)

## Overview and API

On JDK 17+, `OneSpillSort.sort(keys)` reorders a primitive `long[]` in unsigned order and returns the route taken. For signed order, XOR each key with `Long.MIN_VALUE` before and after sorting. Run the examples from this directory.

## Source usage

Compile the single source file and open JShell with the compiled package on its class path.

```sh
classes=$(mktemp -d)
javac --release 17 -d "$classes" OneSpillSort.java
jshell --class-path "$classes"
```

```java
import research.algorithms.sorting.OneSpillSort;
long[] keys = {-1L, 8L, 0L, 8L};
String route = OneSpillSort.sort(keys);
if (!java.util.Arrays.equals(keys, new long[] {0, 8, 8, -1L})) throw new AssertionError();
```

### Install from GitHub

<details><summary>Maven · paste under <code>build/plugins</code> in your application's pom.xml</summary>

~~~xml
<plugin>
  <groupId>org.apache.maven.plugins</groupId><artifactId>maven-antrun-plugin</artifactId><version>3.2.0</version>
  <executions><execution><id>fetch-one-spill-sort</id><phase>generate-sources</phase><goals><goal>run</goal></goals>
    <configuration><target>
      <mkdir dir="${project.build.directory}/generated-sources/github/one-spill-sort"/>
      <get src="https://raw.githubusercontent.com/xdlbx/algorithms/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/sorting/one-spill-sort/java/OneSpillSort.java" dest="${project.build.directory}/generated-sources/github/one-spill-sort/OneSpillSort.java" skipexisting="true"/>
      <checksum file="${project.build.directory}/generated-sources/github/one-spill-sort/OneSpillSort.java" algorithm="SHA-256" property="OneSpillSort.digest"/>
      <fail message="Unexpected OneSpillSort source">
        <condition><not><equals arg1="${OneSpillSort.digest}" arg2="ec2896219574ab54d9921a10523f182be97abf3431875bd32268e4cde957858a"/></not></condition>
      </fail>
    </target></configuration>
  </execution></executions>
</plugin>
<plugin>
  <groupId>org.codehaus.mojo</groupId><artifactId>build-helper-maven-plugin</artifactId><version>3.6.1</version>
  <executions><execution><id>compile-one-spill-sort</id><phase>generate-sources</phase><goals><goal>add-source</goal></goals>
    <configuration><sources><source>${project.build.directory}/generated-sources/github/one-spill-sort</source></sources></configuration>
  </execution></executions>
</plugin>
~~~

Run `mvn compile`. The build verifies the source file's SHA-256 before compiling it alongside your application.

</details>

<details><summary>Gradle · paste into build.gradle (Groovy) in a project with the Java plugin</summary>

~~~groovy
def githubSource = configurations.create("sourceForOneSpillSort") { transitive = false }
repositories {
    ivy {
        url = uri("https://raw.githubusercontent.com/xdlbx/algorithms")
        patternLayout { artifact("[revision]/sorting/one-spill-sort/java/[artifact].[ext]") }
        metadataSources { artifact() }
        content { includeModule("github.xdlbx.algorithms", "OneSpillSort") }
    }
}
dependencies {
    add(githubSource.name, "github.xdlbx.algorithms:OneSpillSort:7d0fbc028d0c8607f3c45bdff8980532f45ac1fb@java")
}
def fetchOneSpillSort = tasks.register("fetchOneSpillSort", Copy) {
    from(githubSource)
    into(layout.buildDirectory.dir("generated/sources/github/one-spill-sort"))
    rename { "OneSpillSort.java" }
}
sourceSets.main.java.srcDir(fetchOneSpillSort)
~~~

Run `gradle compileJava`. Gradle resolves the pinned Java source as a dependency and adds it to the main source set.

</details>

[Pinned Java source](https://raw.githubusercontent.com/xdlbx/algorithms/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/sorting/one-spill-sort/java/OneSpillSort.java)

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
  <artifactId>one-spill-sort</artifactId>
  <version>0.1.1</version>
</dependency>
```

To try the packaged JAR directly, run `jshell --class-path target/one-spill-sort-0.1.1.jar` and use the example above. The [Maven manifest](pom.xml) packages the dependency-free public class.

</details>

## Tests

Maven runs the JUnit Jupiter contract suite against the public API. It includes unsigned boundaries and independent oracle comparisons. Test dependencies have test scope.

```sh
mvn test
```

<details>
<summary>JaCoCo coverage and standalone checks</summary>

Run `mvn -Pcoverage verify` to measure JaCoCo line and branch coverage. [Production coverage and scope](../../exact-slot-sort/java/benchmarks/coverage/README.md)

Run the checks from this directory.

```sh
classes=$(mktemp -d)
javac --release 17 -d "$classes" OneSpillSort.java
java -cp "$classes" research.algorithms.sorting.OneSpillSort
```

</details>

## Version and registry

Research source and local packages are available. [Qualification by language](../README.md#version-and-installation) · [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Benchmarks

The [shared Java sorting benchmark](../../exact-slot-sort/java/benchmarks/README.md) describes the workload, controls, timing protocol and results.
