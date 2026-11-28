# Mean-Width Pair Sort

A one-pass scatter certificate with at most n buckets. This is a sorting algorithm for unsigned 64-bit keys in memory. The public functions reorder the caller's sequence and return which route ran.

**Read the [academic paper](Mean-Width-Pair-Sort.pdf) or inspect the [standalone Lean proof](MeanWidthPairSort.lean).** The paper includes a direct comparison to a related placement rule and a separate chart for each of the five measured languages.

## How it works

For n >= 2 let W = floor((max-min)/n) + 1. Compute q(x) = floor((x-min)/W) with unsigned integer arithmetic. Allocate B = q(max)+1 two-record buckets. Emit occupied buckets in order unless a third item hits the same bucket, in which case sort the original by the language fallback.

By construction max-min < nW, so B <= n. When x_i = b+iD+u_i with 0 <= u_i < D and D an unknown positive integer, the span is less than nD and W <= D. Two source indices separated by at least two have keys more than D apart. Thus every permutation succeeds under all offsets, and the complete model sorts arbitrary inputs correctly.

## Where it helps and where it loses

Uniform independent values can create a triple very early. A successful scatter also need not improve latency: object allocation, interpreter loops, specialized radix kernels and existing order can dominate. Real measurements in seconds and centivolts show sharply different rankings. Linear successful time and at most n two-record buckets. This trades per-key division for tighter storage. Exact uint64 arithmetic avoids floating-point loss on large-magnitude keys. Native fallback bounds govern off-promise worst-case time.

On the `trace_seconds` workload with 65,536 keys, the table compares median nanoseconds per key across five runs on an Apple M1 Pro. “Baseline” means the quickest tested competitor with the same input/output representation in that language. See the paper's language pages and the [full comparison table](python/paper/comparison.csv) for the baseline names, timing ranges and typed-array results.

| Language | This algorithm | Fastest baseline |
| --- | ---: | ---: |
| C++ | 2.13 | 4.27 |
| Java | 2.59 | 4.44 |
| Rust | 3.06 | 4.41 |
| Python | 126.94 | 55.67 |
| Ruby | 180.80 | 90.62 |

## Implementations and tests

- [Python](python/), [Java](java/), [Rust](rust/), [Ruby](ruby/), and [C++](cpp/) contain the implementations and their tests or test entry points.
- Verify the proof from this directory with `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true MeanWidthPairSort.lean`. It imports only the standard library. The [recorded audit](python/paper/lean-audit.txt) identifies the foundational axioms.
- Benchmark and build instructions are available for [Python](../exact-slot-sort/python/benchmarks/README.md), [Java](../exact-slot-sort/java/benchmarks/README.md), [Rust](../exact-slot-sort/rust/benchmarks/README.md), [Ruby](../exact-slot-sort/ruby/benchmarks/README.md), and [C++](../exact-slot-sort/cpp/benchmarks/README.md). Each benchmark directory retains the original per-trial CSV.
- The [shared fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) rebuilds the common inputs. The [paper generator](../exact-slot-sort/python/paper/build_sort_papers.py) uses the recorded trials and the [editable study text](python/paper/study.json).

## Related work

Toussaint already studied extrema-derived equal-width bucket sorting. We treat this as a verified deterministic two-record specialization and a comparison of integer and dyadic fits. No universal speed or priority claim follows from the benchmark. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).
