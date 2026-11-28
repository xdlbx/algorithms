# Twin Bucket Sort in Go

[![CC0 1.0 Universal for original work](../../exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../exact-slot-sort/python/paper/badges/native-platforms.svg)](../../exact-slot-sort/python/release/platforms/matrix.md#twin-bucket-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On one million uniform PBBS keys on Apple M1 Pro, Twin-Bucket Sort was slower than counting sort with the known key bound (**67.34&nbsp;ms** versus **6.22&nbsp;ms**). [Tested implementation](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/src/go_ports.go) · [NIST counting sort](https://xlinux.nist.gov/dads/HTML/countingsort.html) · [Measured times](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

To restore playback order for per-frame audio peaks, `Sort(keys)` can handle several pairs caused by a clip offset. For 8-sample frames starting at 4, `[42, 14, 30, 10, 46, 24]` sorts to `[10, 14, 24, 30, 42, 46]` by ordering three pairs. [How a clip offset produces several pairs](../README.md#what-problem-does-this-solve)

[Source example](#source-usage) · [Install from GitHub](#install-from-github) · [Study](../README.md) · [Paper](../Twin-Bucket-Sort.pdf) · [Free reuse (CC0)](../../../README.md#reuse)

## Overview and API

In Go 1.22+, `twinbucket.Sort(keys)` sorts a `[]uint64` in place and returns the route taken. It handles nil and empty slices, duplicates and the full unsigned range. On fallback it uses `slices.Sort`. The module path is `github.com/xdlbx/algorithms/sorting/twin-bucket-sort/go`.

## Source usage

Run the checked-in Go example from this module directory. It calls the exported API and compares the result with the example output.

~~~sh
go test -run '^Example' -v .
~~~

### Install from GitHub

<details>
<summary>Go module and consumer example</summary>

In an empty application directory, initialize a module and fetch this exact source revision. An existing Go project can start with the second command. The command uses GitHub directly and leaves Go checksum verification enabled.

```sh
go mod init example.org/algorithm-demo
GOPROXY=direct go get github.com/xdlbx/algorithms/sorting/twin-bucket-sort/go@7d0fbc028d0c8607f3c45bdff8980532f45ac1fb
```

Save this as `main.go` and run `go run .` from your application directory.

```go
package main

import (
    "fmt"
    twinbucket "github.com/xdlbx/algorithms/sorting/twin-bucket-sort/go"
)

func main() {
    keys := []uint64{7, 1, 7, 0}
    twinbucket.Sort(keys)
    fmt.Println(keys) // [0 1 7 7]
}
```

</details>

## Local package usage

<details>
<summary>Use a local module with go mod replace</summary>

For a local consumer with its own `go.mod`, replace the absolute path with the path to a local checkout of this repository.

```sh
go mod edit -require=github.com/xdlbx/algorithms/sorting/twin-bucket-sort/go@v0.0.0
go mod edit -replace=github.com/xdlbx/algorithms/sorting/twin-bucket-sort/go=/absolute/path/to/algorithms/sorting/twin-bucket-sort/go
```

Import `"github.com/xdlbx/algorithms/sorting/twin-bucket-sort/go"` and `"fmt"`, then call the function.

```go
keys := []uint64{9, 1, 5}
route := twinbucket.Sort(keys)
fmt.Println(keys, route)
```

</details>

## Tests

Run `go test -count=1 ./...` in this directory.

<details>
<summary>Coverage, race detection, fuzzing and benchmarks</summary>

These commands run from this Go module directory. Testing used Go 1.27.4 on darwin/arm64.

```sh
go test -count=1 -cover ./...
go vet ./...
go test -race ./...
go test -run '^$' -fuzz '^FuzzSort$' -fuzztime=5s -parallel=2 .
go test -run '^$' -bench . -benchmem .
```

The tests and executable example passed. The deterministic suite covered **95.7%** of Go statements. The recorded short fuzz campaign executed **4,172** inputs. The shared study records controls, paired results and the tested contract. [Go comparison study](../../exact-slot-sort/go/study/README.md)

</details>

## Version and registry

Research source and local packages are available. [Qualification by language](../README.md#version-and-installation) · [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)
