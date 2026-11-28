# Bracket Count

Bracket Count computes the intersection cardinality of two already sorted, distinct arrays of unsigned 32-bit integers. It clips both arrays to their common key range. If one clipped segment fills every integer between its endpoints, two bounds queries give the count. Other cases use a merge or galloping search.

**The discovery pilot closed after missing its speed criterion.** On all 199 adjacent pairs from the public Roaring census-income archive, the candidate took 1.539× and 1.597× the fastest same-contract alternative, measured by median paired time in two independent CPython workers. Only two pairs used the density certificate. A native four-lane SIMD intersection was the most frequent winner. Bracket Count has no qualified release. [Full study and reproduction](python/benchmarks/discovery/) · [Preregistered comparison](python/benchmarks/discovery/PLAN.md) · [Research queue](https://github.com/xdlbx/algorithms/blob/main/RESEARCH_QUEUE.md)
