# Anchor Mask Counter in Go

Discovers a short witness, then intersects its possible phases in a 64-bit word. Broad windows use scalar intersection and exclusion merging. The public function `Count(keys []uint64, width uint64, capacity int) uint64` reads an ascending slice and counts offsets in [0, width) for which each width-sized bin holds at most capacity keys. The caller supplies sorted input. Zero width and nonpositive capacity panic. Empty input returns width. The input is never mutated.

## Overview and API

The module path is `github.com/xdlbx/algorithms/intervals/anchor-mask-counter/go` and its package name is `anchormask`. It requires Go 1.22 or newer and the Go standard library. Testing used Go 1.27.4 on darwin/arm64. This is a source-level research port.

## Source usage

Run the checked-in Go example from this module directory. It calls the exported API and compares the result with the example output.

~~~sh
go test -run '^Example' -v .
~~~

## Local package usage

For a local consumer with its own `go.mod`, replace the absolute path with the path to a checkout of this private repository.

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
