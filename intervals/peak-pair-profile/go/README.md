# Peak Pair Profile in Go

## Overview and API

Return a histogram of peak load versus the number of clock origins, in increasing peak order. Supply sorted unsigned 64-bit event ticks and a positive unsigned width. Equal coordinates are distinct events.

## Source usage

```go
import peakpair "github.com/xdlbx/algorithms/intervals/peak-pair-profile/go"

result := peakpair.Profile([]uint64{0, 0, 1, 3}, 3)
```

## Local package usage

In a consumer module, run `go mod edit -replace github.com/xdlbx/algorithms/intervals/peak-pair-profile/go=/absolute/path/to/peak-pair-profile/go`, then `go mod tidy`. The checked-out go.mod declares the supported toolchain.

## Tests

```sh
go test -count=1 ./...
```

## Version and registry

[Current qualification and installation](../README.md#version-and-installation). Pin the release tag where listed or the full source commit for a research revision.
