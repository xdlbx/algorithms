# Twin-Bucket Sort

Removing the global collision budget on a compact binary grid. This is a sorting algorithm for unsigned 64-bit keys in memory. The public functions reorder the caller's sequence and return which route ran.

**Read the [academic paper](Twin-Bucket-Sort.pdf) or inspect the [standalone Lean proof](TwinBucketSort.lean).** The paper includes a direct comparison to a related placement rule and a separate chart for each of the five measured languages.

## How it works

For n >= 2 use s = bit_length((max-min) // n). Address q(x) = (x >> s) - (min >> s). Allocate B = q(max) + 1 buckets. Each bucket can hold two keys. A third insertion into the same bucket triggers native sorting of the original; otherwise scan the buckets and order each pair.

Every permutation of one jittered key per consecutive cell of power-of-two width D is accepted for n >= 4, with any common translation that keeps keys in range. The span recovers D. Two keys whose source indices differ by at least two are more than D units apart, so they cannot collide in the same width-D cell. At most n + 1 physical buckets are required.

## Where it helps and where it loses

Upper rounding can make a fitted bucket wider than a nonbinary source interval. A triple can then force fallback. Deciding when the additional scan and larger two-record table pay off is a hardware and runtime question. With constant capacity, a successful attempt has O(n+B) time and O(B) auxiliary memory. B <= n+1. A failed attempt adds O(n) work to fallback. The C++ structure uses two words and an occupancy byte per physical bucket, excluding overhead.

On the `half_shift` workload with 65,536 keys, the table compares median nanoseconds per key across five runs on an Apple M1 Pro. “Baseline” means the quickest tested competitor with the same input/output representation in that language. See the paper's language pages and the [full comparison table](python/paper/comparison.csv) for the baseline names, timing ranges and typed-array results.

| Language | This algorithm | Fastest baseline |
| --- | ---: | ---: |
| C++ | 6.88 | 7.20 |
| Java | 9.29 | 8.03 |
| Rust | 7.46 | 6.47 |
| Python | 166.56 | 66.29 |
| Ruby | 296.45 | 107.04 |

## Implementations and tests

- [Python](python/), [Java](java/), [Rust](rust/), [Ruby](ruby/), and [C++](cpp/) contain the implementations and their tests or test entry points.
- Verify the proof from this directory with `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true TwinBucketSort.lean`. It imports only the standard library. The [recorded audit](python/paper/lean-audit.txt) identifies the foundational axioms.
- Benchmark and build instructions are available for [Python](../exact-slot-sort/python/benchmarks/README.md), [Java](../exact-slot-sort/java/benchmarks/README.md), [Rust](../exact-slot-sort/rust/benchmarks/README.md), [Ruby](../exact-slot-sort/ruby/benchmarks/README.md), and [C++](../exact-slot-sort/cpp/benchmarks/README.md). Each benchmark directory retains the original per-trial CSV.
- The [shared fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) rebuilds the common inputs. The [paper generator](../exact-slot-sort/python/paper/build_sort_papers.py) uses the recorded trials and the [editable study text](python/paper/study.json).

## Related work

This is fixed-capacity distribution sorting. Previous interpolation and learned sorters already distribute numerical keys to ordered buckets. The contribution is an explicit phase-robust input family, a verified finite-space bound, and a five-language cost comparison. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).
