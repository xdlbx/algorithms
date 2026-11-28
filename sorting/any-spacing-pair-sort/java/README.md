# Any-Spacing Pair Sort in Java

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

This implementation is available from this repository for source use and local packaging. Its private language release is withheld under the public-workload rule. Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.137x. The public benchmark missed the 10% saving. [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Benchmarks

The [shared Java sorting benchmark](../../exact-slot-sort/java/benchmarks/README.md) describes the workload, controls, timing protocol and results.
