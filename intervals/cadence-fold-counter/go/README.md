# Cadence Fold Counter in Go

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#cadence-fold-counter)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** Across eight held-out PhysioNet ECG records (2,048 beats, width 1,280 ticks, capacity 15), the paired median was 0.995× the fastest alternative’s time in worker A. On the second record, the bitset counter was fastest and Go Cadence Fold took 2.14× its time.
>
> [Bitset counter code](../../anchor-mask-counter/go/study/controls.go#L258) · [Timings](../python/benchmarks/rust-go/results/heldout/pairs.csv)
<!-- /performance-verdict -->

For a periodic event log, this counter measures how many reporting-grid offsets keep every bin within a chosen capacity. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

## Overview and API

Return the number of integer clock origins for which every width-sized bin obeys the stated capacity. Supply sorted unsigned 64-bit event ticks and a positive unsigned width. Equal coordinates are distinct events.

## Source usage

```go
import cadencefold "github.com/xdlbx/algorithms/intervals/cadence-fold-counter/go"

result := cadencefold.Count([]uint64{0, 0, 1, 3}, 3, 2)
```

### Install from GitHub

In an empty application directory, initialize a module and fetch this exact source revision. An existing Go project can start with the second command. The command uses GitHub directly and leaves Go checksum verification enabled.

```sh
go mod init example.org/algorithm-demo
GOPROXY=direct go get github.com/xdlbx/algorithms/intervals/cadence-fold-counter/go@7d0fbc028d0c8607f3c45bdff8980532f45ac1fb
```

Save this as `main.go` and run `go run .` from your application directory.

```go
package main

import (
    "fmt"
    cadencefold "github.com/xdlbx/algorithms/intervals/cadence-fold-counter/go"
)

func main() {
    fmt.Println(cadencefold.Count([]uint64{0, 1}, 3, 1)) // 1
}
```

## Local package usage

In a consumer module, run `go mod edit -replace github.com/xdlbx/algorithms/intervals/cadence-fold-counter/go=/absolute/path/to/cadence-fold-counter/go`, then `go mod tidy`. The checked-out go.mod declares the supported toolchain.

## Tests

```sh
go test -count=1 ./...
```

## Version and registry

[Current qualification and installation](../README.md#version-and-installation). Pin the release tag where listed or the full source commit for a research revision.
