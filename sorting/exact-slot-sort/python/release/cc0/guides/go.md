# Go source

**Before adopting a port for speed.** Only Rank Raster Profile in C++ and Rust qualified on the measured Apple M1 Pro taxi workloads. With 32,768 yellow-taxi pickups per date, C++ qualified for 300-second bins and Rust for 60-second bins. All other algorithm–language ports in this archive are experimental. Use the measured alternatives for your workload as the starting point. [Speed results and competing implementations](https://github.com/xdlbx/algorithms/blob/main/sorting/exact-slot-sort/python/release/alternatives.md)

From this directory, run `go build ./...` and `go test ./...`. The module name and minimum Go version appear in go.mod. To consume this local copy in another Go module, add a replace directive from that module name to the absolute path of this directory and require the module. The exported functions accept unsigned 64-bit inputs.
