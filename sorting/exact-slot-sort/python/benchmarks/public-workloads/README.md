# Public sorting benchmark replications

The earlier sorting papers used project-designed generators, including regularly spaced inputs that deliberately exercise each fast path. They also used meter timestamps and voltages from a public UCI dataset. This directory adds independently specified workloads, generators, inputs and upstream verification. All performance results here come from one Apple M1 Pro. A verified result concerns the tested host, API and workload. [UCI household electricity data](https://archive.ics.uci.edu/dataset/235/individual+household+electric+power+consumption)

| Source | Standard workload actually run | Local comparison |
|---|---|---|
| [NASA NPB 3.4.4 IS](https://www.nas.nasa.gov/software/npb.html) | Original OpenMP reference, one thread, Classes S, W and A. NASA's verification passed in all three. | Ten successive input states per class. Five C++ sorters and six controls sort the same values end to end as unsigned 64-bit keys. Compare complete outputs and five reference ranks per timing. Five additional languages replay classes S and W. [C++ and upstream results](nas/) · [Five-language replay](nas/ports/) |
| [CMU PBBS integerSort](https://cmuparlay.github.io/pbbsbench/benchmarks/integerSort.html) | Pinned version 2 generators, serial and parallel reference implementations and isortCheck. Two key-only distributions at the published small size of 10 million and a scaled size of one million. | Five sorters across C++, Java, Rust, Go, Python and Ruby, plus the existing Swift and JavaScript Mean-Width ports. C++ also runs actual PBBS kernels with matched uint64 inputs and copyback. The ten-million-key cross-language runs are correctness-only outside C++. [Run, raw timings and controls](pbbs/) |
| [Sort Benchmark](https://www.ordinal.com/gensort.html) | gensort 1.5 generates uniform and skewed binary records. valsort checks every result. Each record has a ten-byte key and 90-byte payload. | Five C++ sorters via lossless prefix/index adapters, two full-record comparison sorts, indexed byte radix, and two alternative kernels through the same adapter. Three offsets at 65,536 and one million records. [Run and checked observations](sort-benchmark/) |

## Release decisions

These benchmarks form the common sorting evidence for new and existing ports. Keep earlier project-designed inputs to understand mechanisms and worst cases. For a release, name the externally defined workload and operating mode, record a median paired elapsed-time saving of at least 10% against the strongest applicable alternatives, and independently confirm it. A correct output or a win over the language default alone cannot establish that result. [Collection release rule](../../release/)

## Reading the comparisons

[cpp-summary.csv](cpp-summary.csv) contains all 55 candidate comparisons across 11 C++ workload and size combinations. Each row selects the external control with the lowest median elapsed time and reports the median of its paired time ratios divided by the candidate time. A ratio below one favors the control. Each suite retains its original units, comparison method and controls in its own directory. The separate [PBBS language table](pbbs/results/candidate-summary.csv) uses the fastest eligible external method on each repetition. Those methods can differ within a row.

NASA's official rate measures its ranking kernel. The local complete-sort ratios use different timing boundaries. PBBS's two payload-carrying cases and larger 100-million-key setting were outside this experiment. The Sort Benchmark comparison times one host's in-memory sort, including adapter costs. It produces no distributed or disk-throughput ranking. PBBS passes reuse a deterministic fixture, NASA iterations are related and the smaller Sort Benchmark records are prefixes of the larger inputs at the same offset. Repetitions therefore do not provide independent population samples.

## Reproduce

The three linked directories document downloads, version pins, checksums, compiler or runtime requirements, timing boundaries and original verification commands. Keep generated binary and text inputs in a separate scratch directory. After reproducing or obtaining the recorded CSVs, rebuild the C++ summary and figures from the repository root.

```sh
bench=sorting/exact-slot-sort/python/benchmarks
python3 "$bench/public-workloads/summarize.py"
python3 sorting/exact-slot-sort/python/paper/public_page.py
```

The summary only needs Python. Regenerating README figures also requires ReportLab, pypdfium2 and Pillow. See each algorithm's PDF for experiments on its intended use cases and the evidence behind each language's release decision. [Release comparison with specialized controls](../strengthened-controls/)
