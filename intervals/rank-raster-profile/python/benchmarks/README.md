# Rank Raster Profile benchmarks

The input is one completed sample of observed events, with repeated timestamps retained. The answer gives a peak event count and a number of clock alignments per output pair. This measures whether the peak in a historical report is sensitive to its minute boundary. It is a computation benchmark on real trip records. [Worked example and interpretation](../../README.md#what-problem-does-this-solve)

- [Yellow-taxi source timestamps and sampling](corpus/)
- [C++ and Java measurements](native/)
- [Rust measurements](rust-study/)
- [Green-taxi density transfer](green-taxi-transfer/)
- [Linux x86-64 rerun](linux-x86/)
- [Python and Ruby calling costs](bindings/)
