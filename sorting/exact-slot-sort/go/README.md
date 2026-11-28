# Exact Slot Sort in Go

[![CC0 1.0 Universal for original work](../python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../python/paper/badges/native-platforms.svg)](../python/release/platforms/matrix.md#exact-slot-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only. This implementation was slower on the public benchmark.** For one million uniform CMU PBBS integer keys on an Apple M1 Pro, Exact Slot Sort took **68.06 ms**. The fastest method tested was counting sort with the known key bound at **6.22 ms**. [Tested implementation](../python/benchmarks/public-workloads/pbbs/src/go_ports.go) · [NIST counting sort](https://xlinux.nist.gov/dads/HTML/countingsort.html) · [Measured times](../python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

For a parallel file comparison, `Sort(keys)` can put the first differing byte of each consecutive aligned block back in file order. The offsets `[27, 3, 17, 12]` occupy four different 8-byte blocks and sort to `[3, 12, 17, 27]` by direct placement. [Why one offset per block helps](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

Assigns one key to each fitted dyadic slot. A collision or endpoint mismatch selects the standard sorter. The public function `Sort(keys []uint64) string` sorts the caller's slice in ascending unsigned order. Aliases observe the same result. Duplicates, nil, empty and full-width values are supported. Its return value names the placement, repair, or fallback path. Fallback uses standard-library `slices.Sort`. The API accepts keys without payloads.

## Overview and API

The module path is `github.com/xdlbx/algorithms/sorting/exact-slot-sort/go` and its package name is `exactslot`. It requires Go 1.22 or newer and the Go standard library. Testing used Go 1.27.4 on darwin/arm64. This is a source-level research port.

## Source usage

Run the checked-in Go example from this module directory. It calls the exported API and compares the result with the example output.

~~~sh
go test -run '^Example' -v .
~~~

### Install from GitHub

In an empty application directory, initialize a module and fetch this exact source revision. An existing Go project can start with the second command. The command uses GitHub directly and leaves Go checksum verification enabled.

```sh
go mod init example.org/algorithm-demo
GOPROXY=direct go get github.com/xdlbx/algorithms/sorting/exact-slot-sort/go@7d0fbc028d0c8607f3c45bdff8980532f45ac1fb
```

Save this as `main.go` and run `go run .` from your application directory.

```go
package main

import (
    "fmt"
    exactslot "github.com/xdlbx/algorithms/sorting/exact-slot-sort/go"
)

func main() {
    keys := []uint64{7, 1, 7, 0}
    exactslot.Sort(keys)
    fmt.Println(keys) // [0 1 7 7]
}
```

## Local package usage

For a local consumer with its own `go.mod`, replace the absolute path with the path to a local checkout of this repository.

```sh
go mod edit -require=github.com/xdlbx/algorithms/sorting/exact-slot-sort/go@v0.0.0
go mod edit -replace=github.com/xdlbx/algorithms/sorting/exact-slot-sort/go=/absolute/path/to/algorithms/sorting/exact-slot-sort/go
```

Import `"github.com/xdlbx/algorithms/sorting/exact-slot-sort/go"` and `"fmt"`, then call the function.

```go
keys := []uint64{9, 1, 5}
route := exactslot.Sort(keys)
fmt.Println(keys, route)
```

## Tests

Run from this Go module directory.

```sh
go test -count=1 -cover ./...
go vet ./...
go test -race ./...
go test -run '^$' -fuzz '^FuzzSort$' -fuzztime=5s -parallel=2 .
go test -run '^$' -bench . -benchmem .
```

The tests and executable example passed. The deterministic suite covered **100.0%** of Go statements. The recorded short fuzz campaign executed **129,761** inputs. The shared study records controls, paired results and the tested contract. [Go comparison study](../../exact-slot-sort/go/study/README.md)

## Version and registry

This implementation is available from this repository for source use and local packaging. Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.091x. The public benchmark missed the 10% saving. [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)
