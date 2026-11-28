# One-Spill Sort

A bounded repair for one excess bucket assignment. This is a sorting algorithm for unsigned 64-bit keys in memory. The public functions reorder the caller's sequence and return which route ran.

**Read the [academic paper](One-Spill-Sort.pdf) or inspect the [standalone Lean proof](OneSpillSort.lean).** The paper includes a direct comparison to a related placement rule and a separate chart for each of the five measured languages.

## How it works

For n >= 2, set s = bit_length((max-min) // n) and q(x) = (x >> s) - (min >> s). Require q(max) = n - 1. Record the first key in each slot and one overflow key with its slot. A second overflow triggers fallback on the untouched original. With one overflow, skip the sole empty slot and emit the two keys of the double slot in sorted order.

After the endpoint guard passes, the fast path succeeds exactly when all ranks are in bounds and at least n - 1 different ranks occur. A single doubled bucket can contain equal keys. The Lean reference returns a sorted permutation for arbitrary inputs. Two bulk-copy decompositions in the original native design are equivalent to the cell scan.

## Where it helps and where it loses

A bounded repair is useful for isolated defects. It offers little help when many independently jittered keys cross a fixed grid boundary. For n >= 4 and binary width D >= 2, after half-cell translation with independent uniform within-cell residuals, the exact acceptance probability is (1 + choose(n-1,2)) / 2^(n-1). The success path takes linear time, n primary key slots, occupancy and constant spill storage. The cost is linear plus the chosen fallback on rejection. The theoretical model counts keys; allocator overhead and object representations differ by language.

On the `one_late` workload with 65,536 keys, the table compares median nanoseconds per key across five runs on an Apple M1 Pro. “Baseline” means the quickest tested competitor with the same input/output representation in that language. See the paper's language pages and the [full comparison table](python/paper/comparison.csv) for the baseline names, timing ranges and typed-array results.

| Language | This algorithm | Fastest baseline |
| --- | ---: | ---: |
| C++ | 1.62 | 4.01 |
| Java | 1.99 | 4.29 |
| Rust | 1.84 | 3.78 |
| Python | 93.44 | 63.42 |
| Ruby | 141.62 | 109.77 |

## Implementations and tests

- [Python](python/), [Java](java/), [Rust](rust/), [Ruby](ruby/), and [C++](cpp/) contain the implementations and their tests or test entry points.
- Verify the proof from this directory with `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true OneSpillSort.lean`. It imports only the standard library. The [recorded audit](python/paper/lean-audit.txt) identifies the foundational axioms.
- Benchmark and build instructions are available for [Python](../exact-slot-sort/python/benchmarks/README.md), [Java](../exact-slot-sort/java/benchmarks/README.md), [Rust](../exact-slot-sort/rust/benchmarks/README.md), [Ruby](../exact-slot-sort/ruby/benchmarks/README.md), and [C++](../exact-slot-sort/cpp/benchmarks/README.md). Each benchmark directory retains the original per-trial CSV.
- The [shared fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) rebuilds the common inputs. The [paper generator](../exact-slot-sort/python/paper/build_sort_papers.py) uses the recorded trials and the [editable study text](python/paper/study.json).

## Related work

Predicted positions and collision handlers are established. This experiment isolates a single-spill policy; it measures its benefit against a matched bucket sorter as well as mature library implementations. It also records the cost when the constructed input exceeds the budget by exactly one. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).
