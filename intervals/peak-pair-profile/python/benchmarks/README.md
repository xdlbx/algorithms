# Peak Pair Profile benchmarks

The input is an observed event stream. For each placement of a fixed-width reporting grid, the function finds the busiest bin. Its output counts the placements producing each peak. In `[(2, 2), (3, 58)]`, two placements produced a peak of two and 58 produced a peak of three. [Worked example and interpretation](../../README.md#what-problem-does-this-solve)

- [NYC pickup and cluster-submission workloads](corpus/)
- [C++ and Java](native/)
- [Go](go-study/)
- [Rust](rust-study/)
- [Python and Ruby](interpreted/)
