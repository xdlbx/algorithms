# Java source

**Before adopting a port for speed.** Only Rank Raster Profile in C++ and Rust qualified on the measured Apple M1 Pro taxi workloads. With 32,768 yellow-taxi pickups per date, C++ qualified for 300-second bins and Rust for 60-second bins. All other algorithm–language ports in this archive are experimental. Use the measured alternatives for your workload as the starting point. [Speed results and competing implementations](https://github.com/xdlbx/algorithms/blob/main/sorting/exact-slot-sort/python/release/alternatives.md)

Use JDK 17 or later. The public class is in the Java file whose name matches the algorithm. A standalone consumer can compile it with `javac -d classes YourAlgorithm.java` and add `classes` to its classpath. Use the package declaration and public static methods in that file when importing the API. Java `long` values represent the bits of an unsigned 64-bit integer.

Run `mvn test` to execute the included JUnit tests, or `mvn package` to produce the local JAR under `target/`. Maven may download its plugins and test libraries independently.
