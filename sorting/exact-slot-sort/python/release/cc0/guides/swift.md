# Mean Width Pair Sort in Swift

**Before adopting a port for speed.** Only Rank Raster Profile in C++ and Rust qualified on the measured Apple M1 Pro taxi workloads. With 32,768 yellow-taxi pickups per date, C++ qualified for 300-second bins and Rust for 60-second bins. All other algorithm–language ports in this archive are experimental. Use the measured alternatives for your workload as the starting point. [Speed results and competing implementations](https://github.com/xdlbx/algorithms/blob/main/sorting/exact-slot-sort/python/release/alternatives.md)

From this directory, use `swift build -c release` and `swift run -c release MeanWidthPairSortChecks`. The library product is `MeanWidthPairSort`. For a local SwiftPM dependency, use `.package(path: "/path/to/this/swift")` and add its library product to your application's target. The implementation in `Sources/` accepts UInt64 keys.
