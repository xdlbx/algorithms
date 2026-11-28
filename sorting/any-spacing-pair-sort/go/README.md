# Any-Spacing Pair Sort in Go

Rounds the fitted mean width down to a power of two, then orders up to two keys per bucket. A third occupant selects the standard sorter. The public function `Sort(keys []uint64) string` sorts the caller's slice in ascending unsigned order. Aliases observe the same result. Duplicates, nil, empty and full-width values are supported. Its return value names the placement, repair, or fallback path. Fallback uses standard-library `slices.Sort`. The API accepts keys without payloads.

## Use the research module

The module path is `github.com/xdlbx/algorithms/sorting/any-spacing-pair-sort/go` and its package name is `anyspacing`. It requires Go 1.22 or newer and the Go standard library. Testing used Go 1.27.4 on darwin/arm64. This is a source-level research port.

For a local consumer with its own `go.mod`, replace the absolute path with the path to a checkout of the private `research/go-ports` branch.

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

## Test and reproduce

Run from this Go module directory.

```sh
go test -count=1 -cover ./...
go vet ./...
go test -race ./...
go test -run '^$' -fuzz '^FuzzSort$' -fuzztime=5s -parallel=2 .
go test -run '^$' -bench . -benchmem .
```

The tests and executable example passed. The deterministic suite covered **95.7%** of Go statements. The recorded short fuzz campaign executed **16,229** inputs. The shared study records controls, paired results and the tested contract. [Go comparison study](../../exact-slot-sort/go/study/README.md)
