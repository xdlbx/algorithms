# Any-Spacing Pair Sort in Go

Rounds the fitted mean width down to a power of two, then orders up to two keys per bucket. A third occupant selects the standard sorter. The public function `Sort(keys []uint64) string` sorts the caller's slice in ascending unsigned order. Aliases observe the same result. Duplicates, nil, empty and full-width values are supported. Its return value names the placement, repair, or fallback path. Fallback uses standard-library `slices.Sort`. The API accepts keys without payloads.

## Overview and API

The module path is `github.com/xdlbx/algorithms/sorting/any-spacing-pair-sort/go` and its package name is `anyspacing`. It requires Go 1.22 or newer and the Go standard library. Testing used Go 1.27.4 on darwin/arm64. This is a source-level research port.

## Source usage

Run the checked-in Go example from this module directory. It calls the exported API and compares the result with the example output.

~~~sh
go test -run '^Example' -v .
~~~

## Local package usage

For a local consumer with its own `go.mod`, replace the absolute path with the path to a checkout of this private repository.

```sh
go mod edit -require=github.com/xdlbx/algorithms/sorting/any-spacing-pair-sort/go@v0.0.0
go mod edit -replace=github.com/xdlbx/algorithms/sorting/any-spacing-pair-sort/go=/absolute/path/to/algorithms/sorting/any-spacing-pair-sort/go
```

Import `"github.com/xdlbx/algorithms/sorting/any-spacing-pair-sort/go"` and `"fmt"`, then call the function.

```go
keys := []uint64{9, 1, 5}
route := anyspacing.Sort(keys)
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

The tests and executable example passed. The deterministic suite covered **95.7%** of Go statements. The recorded short fuzz campaign executed **16,229** inputs. The shared study records controls, paired results and the tested contract. [Go comparison study](../../exact-slot-sort/go/study/README.md)

## Version and registry

This implementation is available from this repository for source use and local packaging. Its private language release is withheld under the public-workload rule. Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.092x. The public benchmark missed the 10% saving. [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)
