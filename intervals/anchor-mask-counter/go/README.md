# Anchor Mask Counter in Go

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#anchor-mask-counter)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On the first held-out month of the UCI household-meter study (256 readings, 61-second bins, capacity one), Anchor Mask took 0.462 µs per query. The fastest tested alternative on that month, the dense difference array, took 0.425 µs. None of the eight public query settings qualified in Go.
>
> [Dense difference array code](study/controls.go#L228) · [Timings](../../phase-window-counter/python/benchmarks/public-workloads/results/paired.csv) · [All eight settings](../../phase-window-counter/python/benchmarks/public-workloads/results/summary.csv)
<!-- /performance-verdict -->

For a batch processor with bursty arrivals, this function counts clock offsets that keep every fixed-width batch within capacity. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

Discovers a short witness, then intersects its possible phases in a 64-bit word. Broad windows use scalar intersection and exclusion merging. The public function `Count(keys []uint64, width uint64, capacity int) uint64` reads an ascending slice and counts offsets in [0, width) for which each width-sized bin holds at most capacity keys. The caller supplies sorted input. Zero width and nonpositive capacity panic. Empty input returns width. The input is never mutated.

## Overview and API

The module path is `github.com/xdlbx/algorithms/intervals/anchor-mask-counter/go` and its package name is `anchormask`. It requires Go 1.22 or newer and the Go standard library. Testing used Go 1.27.4 on darwin/arm64. This is a source-level research port.

## Source usage

Run the checked-in Go example from this module directory. It calls the exported API and compares the result with the example output.

~~~sh
go test -run '^Example' -v .
~~~

### Install from GitHub

In an empty application directory, initialize a module and fetch this exact source revision. An existing Go project can start with the second command. The command uses GitHub directly and leaves Go checksum verification enabled.

```sh
go mod init example.org/algorithm-demo
GOPROXY=direct go get github.com/xdlbx/algorithms/intervals/anchor-mask-counter/go@7d0fbc028d0c8607f3c45bdff8980532f45ac1fb
```

Save this as `main.go` and run `go run .` from your application directory.

```go
package main

import (
    "fmt"
    anchormask "github.com/xdlbx/algorithms/intervals/anchor-mask-counter/go"
)

func main() {
    fmt.Println(anchormask.Count([]uint64{0, 1}, 3, 1)) // 1
}
```

## Local package usage

For a local consumer with its own `go.mod`, replace the absolute path with the path to a local checkout of this repository.

```sh
go mod edit -require=github.com/xdlbx/algorithms/intervals/anchor-mask-counter/go@v0.0.0
go mod edit -replace=github.com/xdlbx/algorithms/intervals/anchor-mask-counter/go=/absolute/path/to/algorithms/intervals/anchor-mask-counter/go
```

Import `"github.com/xdlbx/algorithms/intervals/anchor-mask-counter/go"` and `"fmt"`, then call the function.

```go
phases := anchormask.Count([]uint64{98, 102, 300, 399}, 100, 1)
fmt.Println(phases) // 3
```

## Tests

Run from this Go module directory.

```sh
go test -count=1 -cover ./...
go vet ./...
go test -race ./...
go test -run '^$' -fuzz '^FuzzCount$' -fuzztime=5s -parallel=2 .
go test -run '^$' -bench . -benchmem .
```

The tests and executable example passed. The deterministic suite covered **100.0%** of Go statements. The recorded short fuzz campaign executed **122,236** inputs. The shared study records controls, paired results and the tested contract. [Go comparison study](../../anchor-mask-counter/go/study/README.md)

## Version and registry

This port is available for source use and local packaging. Its public workload results did not qualify for a language release. Across eight public event queries, 1 met the paired rule in discovery and 0 in confirmation. No query passed both panels. [Evidence and raw measurements](../../phase-window-counter/python/benchmarks/public-workloads/)
