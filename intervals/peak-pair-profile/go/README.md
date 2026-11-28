# Peak Pair Profile in Go

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#peak-pair-profile)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** For 32,768 NYC yellow-taxi pickups per date on a 300-second grid, the dense rank raster finished first on all eight held-out dates in one worker. Go Peak Pair took 11.21× its time at the paired median. Use the dense rank raster as the starting comparison for this workload.
>
> [Dense rank raster code](../python/benchmarks/go-study/study/controls.go#L243) · [Timings](../python/benchmarks/go-study/results/summary.csv)
<!-- /performance-verdict -->

For a reporting dashboard, each returned pair gives a busiest-bin count and the number of clock offsets that produced it in the observed data. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

## Overview and API

Return a histogram of peak load versus the number of clock origins, in increasing peak order. Supply sorted unsigned 64-bit event ticks and a positive unsigned width. Equal coordinates are distinct events.

## Source usage

```go
import peakpair "github.com/xdlbx/algorithms/intervals/peak-pair-profile/go"

result := peakpair.Profile([]uint64{0, 0, 1, 3}, 3)
```

### Install from GitHub

In an empty application directory, initialize a module and fetch this exact source revision. An existing Go project can start with the second command. The command uses GitHub directly and leaves Go checksum verification enabled.

```sh
go mod init example.org/algorithm-demo
GOPROXY=direct go get github.com/xdlbx/algorithms/intervals/peak-pair-profile/go@7d0fbc028d0c8607f3c45bdff8980532f45ac1fb
```

Save this as `main.go` and run `go run .` from your application directory.

```go
package main

import (
    "fmt"
    peakpair "github.com/xdlbx/algorithms/intervals/peak-pair-profile/go"
)

func main() {
    fmt.Println(peakpair.Profile([]uint64{0, 1}, 3)) // [{1 1} {2 2}]
}
```

## Local package usage

In a consumer module, run `go mod edit -replace github.com/xdlbx/algorithms/intervals/peak-pair-profile/go=/absolute/path/to/peak-pair-profile/go`, then `go mod tidy`. The checked-out go.mod declares the supported toolchain.

## Tests

```sh
go test -count=1 ./...
```

## Version and registry

[Current qualification and installation](../README.md#version-and-installation). Pin the release tag where listed or the full source commit for a research revision.
