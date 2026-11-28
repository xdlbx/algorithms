# Ruby source

**Before adopting a port for speed.** Only Rank Raster Profile in C++ and Rust qualified on the measured Apple M1 Pro taxi workloads. With 32,768 yellow-taxi pickups per date, C++ qualified for 300-second bins and Rust for 60-second bins. All other algorithm–language ports in this archive are experimental. Use the measured alternatives for your workload as the starting point. [Speed results and competing implementations](https://github.com/xdlbx/algorithms/blob/main/sorting/exact-slot-sort/python/release/alternatives.md)

From this directory, run `gem build *.gemspec` followed by `gem install --local ./NAME-VERSION.gem`, substituting the filename printed by the build. To use the source directly, place `lib` on Ruby's load path and require the algorithm by its underscored name. Its module exposes the sorting, counting or profile method in `lib/`. For example, from Exact Slot Sort's Ruby folder, run `ruby -Ilib -rexact_slot_sort -e 'p ExactSlotSort.methods(false)'`.

The local Minitest entry is under `test/`. It can be run with `ruby test/test_*.rb` when Minitest is available. Keep the directory tree intact for tests that import the shared project contract. Mean Width Pair Sort and Rank Raster Profile also include native wrappers for the sibling C ABI implementation.
