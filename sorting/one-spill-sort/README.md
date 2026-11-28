# One-Spill Sort

A bounded repair for one excess bucket assignment. This is a sorting algorithm for unsigned 64-bit keys in memory. The public functions reorder the caller's sequence and return which route ran.

<!-- readme-comparison:start -->

[![One-Spill Sort against the fastest measured baseline for each language and input family](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Each cell names the eligible baseline with the smallest median elapsed time and shows the median of its paired time ratios to One-Spill Sort. The candidate was faster in 11 cells, slower in 65. Controls include library sorts, radix and counting methods where measured. NumPy and Numo round trips include conversion to and from the caller’s container. The papers separately report prebuilt typed arrays.

[Chart values](python/paper/readme-comparison.csv) · [Chart source](../exact-slot-sort/python/paper/build_readme_charts.py) · [Python timings](../exact-slot-sort/python/benchmarks/timings.csv) · [Java timings](../exact-slot-sort/java/benchmarks/timings.csv) · [Rust timings](../exact-slot-sort/rust/benchmarks/timings.csv) · [Ruby timings](../exact-slot-sort/ruby/benchmarks/timings.csv)

<!-- readme-comparison:end -->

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

## Million-key workloads

The [large-input study](../exact-slot-sort/python/benchmarks/large-inputs/) covers 1,048,576 keys per input in Python, Java, Rust and Ruby. The seven families include real meter voltages, timestamps with jitter, full-width random words, duplicate-heavy unsigned extremes, and order-preserving encodings of signed integers, finite binary64 values and eight-byte ASCII identifiers. The encoded-key timings exclude encoding and decoding. The study checks the native value order independently. The [comparison table](../exact-slot-sort/python/benchmarks/large-inputs/comparison.csv) identifies the fastest measured compatible baseline for every family and language.

## Implementations and tests

- [Python](python/), [Java](java/), [Rust](rust/), [Ruby](ruby/), and [C++](cpp/) contain the implementations and their tests or test entry points.
- Verify the proof from this directory with `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true OneSpillSort.lean`. It imports only the standard library. The [recorded audit](python/paper/lean-audit.txt) identifies the foundational axioms.
- Benchmark and build instructions are available for [Python](../exact-slot-sort/python/benchmarks/README.md), [Java](../exact-slot-sort/java/benchmarks/README.md), [Rust](../exact-slot-sort/rust/benchmarks/README.md), [Ruby](../exact-slot-sort/ruby/benchmarks/README.md), and [C++](../exact-slot-sort/cpp/benchmarks/README.md). Each benchmark directory retains the original per-trial CSV.
- The [shared fixture generator](../exact-slot-sort/python/benchmarks/fixtures/generate.py) rebuilds the common inputs. The [paper generator](../exact-slot-sort/python/paper/build_sort_papers.py) uses the recorded trials and the [editable study text](python/paper/study.json).

## Related work

Predicted positions and collision handlers are established. This experiment isolates a single-spill policy; it measures its benefit against a matched bucket sorter as well as mature library implementations. It also records the cost when the constructed input exceeds the budget by exactly one. [Address calculation](https://doi.org/10.1145/320831.320834) · [Equal-width bucket sorting](https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf) · [Learned sorting](https://doi.org/10.1145/3318464.3389752)

See the [open research questions](../exact-slot-sort/python/paper/FRONTIER.md) and the [original C++ study](../one-spill-sort/cpp/research/original-study/Sorting-one-key-per-dyadic-cell.pdf).

## Source and local package usage

The links below cover direct source use, package builds from this checkout and consumer examples. The package version is 0.1.0. Registry releases have not been made.

| Language | Use the source | Use a local package |
| --- | --- | --- |
| Python | [Source usage](python/README.md#source-usage) | [Local package usage](python/README.md#local-package-usage) |
| Ruby | [Source usage](ruby/README.md#source-usage) | [Local package usage](ruby/README.md#local-package-usage) |
| Java | [Source usage](java/README.md#source-usage) | [Local package usage](java/README.md#local-package-usage) |
| Rust | [Source usage](rust/README.md#source-usage) | [Local package usage](rust/README.md#local-package-usage) |
