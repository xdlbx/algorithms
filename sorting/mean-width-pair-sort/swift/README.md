# Mean-Width Pair Sort in Swift

[![CC0 1.0 Universal for original work](../../exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../exact-slot-sort/python/paper/badges/native-platforms.svg)](../../exact-slot-sort/python/release/platforms/matrix.md#mean-width-pair-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only. This implementation was slower on the public benchmark.** For one million uniform CMU PBBS integer keys on an Apple M1 Pro, Mean-Width Pair Sort took **68.54 ms**. The fastest method tested was counting sort with the known key bound at **6.76 ms**. [Tested implementation](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/src/main.swift) · [NIST counting sort](https://xlinux.nist.gov/dads/HTML/countingsort.html) · [Measured times](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

When a meter reports once a minute at varying seconds, `meanWidthPairSort(&keys)` can reconstruct the timestamp order from the batch. The times `[180, 61, 297, 58, 165]` use five fitted 48-second buckets and sort to `[58, 61, 165, 180, 297]`. [How meter times fit into five buckets](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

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

### Install from GitHub

For a SwiftPM executable, save this `Package.swift` at the consumer project root. SwiftPM derives the package identity `algorithms` from the Git URL. The exported library module is `MeanWidthPairSort`.

```swift
// swift-tools-version: 5.7
import PackageDescription

let package = Package(
    name: "Demo",
    dependencies: [
        .package(url: "https://github.com/xdlbx/algorithms.git",
                 revision: "a845740c9ebdb1674d12765d3a55662a68993a95")
    ],
    targets: [
        .executableTarget(name: "Demo", dependencies: [
            .product(name: "MeanWidthPairSort", package: "algorithms")
        ])
    ]
)
```

Save the following as `Sources/Demo/main.swift` and run `swift run -c release Demo`.

```swift
import MeanWidthPairSort
var keys: [UInt64] = [.max, 8, 0, 8]
let route = meanWidthPairSort(&keys)
precondition(keys == [0, 8, 8, .max])
print(route)
```

The example prints `collision_fallback`. This revision places the exact Swift package from catalog revision `7d0fbc0` at the repository root for SwiftPM. [Pinned package tree](https://github.com/xdlbx/algorithms/tree/a845740c9ebdb1674d12765d3a55662a68993a95) · [Catalog source](https://github.com/xdlbx/algorithms/tree/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/sorting/mean-width-pair-sort/swift)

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

This implementation is available from this repository for source use and local packaging. Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.095x. The public benchmark missed the 10% saving. [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Benchmarks

The [language expansion study](../python/benchmarks/language-expansion/README.md) includes the original screen, full comparator holdout, and eight separate million-key correctness cases.
