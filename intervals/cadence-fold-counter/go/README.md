# Cadence Fold Counter in Go

## Overview and API

Return the number of integer clock origins for which every width-sized bin obeys the stated capacity. Supply sorted unsigned 64-bit event ticks and a positive unsigned width. Equal coordinates are distinct events.

## Source usage

```go
import cadencefold "github.com/xdlbx/algorithms/intervals/cadence-fold-counter/go"

result := cadencefold.Count([]uint64{0, 0, 1, 3}, 3, 2)
```

## Local package usage

In a consumer module, run `go mod edit -replace github.com/xdlbx/algorithms/intervals/cadence-fold-counter/go=/absolute/path/to/cadence-fold-counter/go`, then `go mod tidy`. The checked-out go.mod declares the supported toolchain.

## Tests

```sh
go test -count=1 ./...
```

## Version and registry

[Current qualification and installation](../README.md#version-and-installation). Pin the release tag where listed or the full source commit for a research revision.
