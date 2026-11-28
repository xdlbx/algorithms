# Mean-Width Pair Sort in Swift

[Algorithm guide](../README.md) · [Research paper](../Mean-Width-Pair-Sort.pdf)

## Overview and API

`meanWidthPairSort(&keys)` sorts a Swift `[UInt64]` in place. It returns `trivial`, `placed`, `pairs`, or `collision_fallback`. The sort preserves duplicates and covers the full unsigned 64-bit range. This research port passed the published correctness checks. A verified arithmetic-progression control was faster on every held-out real timestamp input at both tested sizes.

## Source usage

From this directory, save the following as `main.swift` in a temporary directory.

```swift
var keys: [UInt64] = [.max, 8, 0, 8]
_ = meanWidthPairSort(&keys)
precondition(keys == [0, 8, 8, .max])
```

Compile and run the function and example together.

```sh
swiftc -O Sources/MeanWidthPairSort/MeanWidthPairSort.swift /path/to/main.swift -o /tmp/mean-width-example
/tmp/mean-width-example
```

## Local package usage

Declare the local package in the dependencies list of your consumer's `Package.swift`.

```swift
.package(name: "MeanWidthPairSort", path: "/absolute/path/to/algorithms/sorting/mean-width-pair-sort/swift")
```

Add the library product to the executable target's dependencies.

```swift
.product(name: "MeanWidthPairSort", package: "MeanWidthPairSort")
```

In your consumer, add `import MeanWidthPairSort` above the example and run `swift run -c release`. The manifest requires Swift tools 5.7 or newer. The measured toolchain used Swift 6.1.2.

## Tests

The test executable uses only the standard library. It verifies 9,331 arrays over an alphabet with unsigned endpoints and tests each reported route.

```sh
swift run -c release MeanWidthPairSortChecks
```

SwiftPM and LLVM measured 39/39 instrumented production lines, 20/20 regions and 1/1 function. This compiler emitted no Swift branch counters. [Coverage data and reproduction](../python/benchmarks/language-expansion/README.md#test-coverage)

## Version and registry

This implementation is available from this repository for source use and local packaging. Its private language release is withheld under the public-workload rule. Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.095x. The public benchmark missed the 10% saving. [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Benchmarks

The [language expansion study](../python/benchmarks/language-expansion/README.md) includes the original screen, full comparator holdout, and eight separate million-key correctness cases.
