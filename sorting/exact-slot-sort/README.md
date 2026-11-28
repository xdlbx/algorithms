# Exact Slot Sort

A five-language replication of a checked rank prediction. This is a sorting algorithm for unsigned 64-bit keys in memory. The public functions reorder the caller's sequence and return which route ran.

**Read the [academic paper](Exact-Slot-Sort.pdf) or inspect the [standalone Lean proof](ExactSlotSort.lean).** The paper includes a direct comparison to a related placement rule and a separate chart for each of the five measured languages.

## How it works

For n >= 2 compute R = max - min and s = bit_length(R // n). Define q(x) = (x >> s) - (min >> s). Require q(max) = n - 1. Keep one slot per predicted rank. Any repeated rank rejects the attempt and the original array is sorted with the language fallback.

Successful placement is equivalent to the predicted ranks forming a permutation of 0 through n - 1. A monotone predictor then yields the keys in strictly increasing order. For n >= 4, one key anywhere in each consecutive binary-aligned cell of width 2^s is sufficient to recover s from the extrema. All input permutations qualify.

## Where it helps and where it loses

The eligibility condition is brittle. One repeated address forces a full fallback, and a range test can reject arrays that a more general bucket algorithm would handle. Existing order and a short key domain often favor a library or counting sorter. The successful word-RAM path takes linear time and n key slots plus occupancy. A rejection adds at most linear work to a full fallback. The complete algorithm preserves all multiplicities, including when duplicate keys force fallback.

On the `aligned_jitter` workload with 65,536 keys, the table compares median nanoseconds per key across five runs on an Apple M1 Pro. “Baseline” means the quickest tested competitor with the same input/output representation in that language. See the paper's language pages and the [full comparison table](python/paper/comparison.csv) for the baseline names, timing ranges and typed-array results.

| Language | This algorithm | Fastest baseline |
| --- | ---: | ---: |
| C++ | 1.86 | 4.16 |
| Java | 1.97 | 4.30 |
| Rust | 1.97 | 3.89 |
| Python | 94.25 | 62.70 |
| Ruby | 144.32 | 110.02 |

## Implementations and tests

- [Python](python/), [Java](java/), [Rust](rust/), [Ruby](ruby/), and [C++](cpp/) contain the implementations and their tests or test entry points.
- Verify the proof from this directory with `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true ExactSlotSort.lean`. It imports only the standard library. The [recorded audit](python/paper/lean-audit.txt) identifies the foundational axioms.
- Benchmark and build instructions are available for [Python](../exact-slot-sort/python/benchmarks/README.md), [Java](../exact-slot-sort/java/benchmarks/README.md), [Rust](../exact-slot-sort/rust/benchmarks/README.md), [Ruby](../exact-slot-sort/ruby/benchmarks/README.md), and [C++](../exact-slot-sort/cpp/benchmarks/README.md). Each benchmark directory retains the original per-trial CSV.
- The [shared fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) rebuilds the common inputs. The [paper generator](../exact-slot-sort/python/paper/build_sort_papers.py) uses the recorded trials and the [editable study text](python/paper/study.json).

## Related work

This is a deterministic specialization of address-calculation sorting. Isaac and Singleton and the later predicted-position scatter of Kristo et al. establish the broader idea. The new material here is the replication, its per-language costs and the joined formal evidence from the original study. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).
