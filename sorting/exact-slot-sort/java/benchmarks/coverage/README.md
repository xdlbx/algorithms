# Java production-code coverage

All seven independent Maven projects expose JUnit Jupiter 5.12.2 tests for their public Java APIs. Their opt-in JaCoCo 0.8.13 profile instruments only the classes packaged by each project's existing compiler includes. The focused contract tests use unsigned comparator reference sorting, explicit wraparound and duplicate scenarios, an independent phase-by-phase bin occupancy oracle, invalid-argument checks and the existing bounded segmented-placement regressions in the two affected sorters. On Corretto 25 with release-17 class files, 20 test methods passed. All seven resulting JARs were loaded and exercised in a pure-JDK consumer.

## Measured counters

The seven production source files reached 367/367 instrumented lines and 281/287 JaCoCo branches (97.91%). Source lines hosting one or more executed instructions count as covered. The line and branch counts exclude the terminal demonstration `main` methods present in some production source files; the application helpers those methods invoke are included. Benchmarks, JUnit code and test dependencies are outside both denominators. One-source-file totals include any nested production record. These counts describe this suite and toolchain.

Any Spacing Pair Sort and Twin Bucket Sort each reached 72/72 lines and 52/55 branches. The remaining outcomes in both correspond to an actual array large enough to select segmented placement, a completely unallocated block encountered during segmented emission, and successful segmented emission without any paired bucket. Small segmented collision and success cases exercise the underlying implementation. The full public capacity dispatch was not exercised. All instrumented production branches were reached in the other five Java algorithms. [Per-algorithm counts and uncovered lines](production-coverage.csv) · [JaCoCo counter definitions](https://www.jacoco.org/jacoco/trunk/doc/counters.html)

## Reproduce

From each `java` directory, run `mvn -Pcoverage verify`. The first run acquires development-only dependencies; after Maven has cached them, `mvn -o -Pcoverage verify` runs offline. The HTML, CSV and XML files appear in the standard `target/site/jacoco` output. After building all seven, run `python3 summarize.py` from this directory to regenerate the committed aggregate, with terminal demonstration methods omitted. To run the contract suite without instrumentation, use `mvn test`.
