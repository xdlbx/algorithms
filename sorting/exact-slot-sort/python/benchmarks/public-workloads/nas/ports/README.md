# NAS IS class S and W across five language APIs

Five algorithms in Java, Rust, Go, Python and Ruby sorted each of the 20 captured key arrays from the official NAS IS 3.4.4 S and W runs. Python and Ruby also exercised the optional Mean-Width native binding through ordinary lists and Arrays. No candidate took an accepted placement route in any of the 54 timed port/class comparisons. No candidate had lower median elapsed time than the fastest available alternative on the same input. [Candidate-level results](results/summary.csv) · [Every method and validation count](results/coverage.csv)

| Language | Closest median candidate / fastest alternative | Complete outputs checked |
|---|---:|---:|
| Java | 13.81 | 210 |
| Rust | 4.68 | 240 |
| Go | 19.57 | 210 |
| Python | 1.40 | 330 |
| Ruby | 1.01 | 240 |

The 1,230 full-output checks comprise 820 correctness or warm-up calls and 410 timed calls. Both classes use the ten successive NASA inputs, and only the tenth iteration in each class is repeated for timing. The five timings reuse the same physical input. They do not supply independently sampled holdouts. Each timed candidate fraction uses the fastest other same-language method on that repeat, including sibling candidates. The control-only fraction is also recorded. The known-range histogram applies to the official small-key input domain in Java, Go and Rust. Python's NumPy and Ruby's Numo controls include the complete input/output conversions. The ordinary Java library comparator is valid here because every key fits the positive signed range. The language adapters preserve their original allocation, randomization and oracle checks. [PBBS language adapters](../../pbbs/src/)

The runner checks the official captured uint32 SHA-256, widens each key to uint64 without changing its value, reconstructs full sorted output by independent exact counts, and checks all five official strict-rank probes for every captured iteration. On the tenth iteration, this oracle also matched the entire official sorted output in each class. [Input and oracle digests](results/inputs.csv) · [Probe and capture provenance](../README.md)

These are independent full-sort API timings. NASA's own reference measures ranking throughput under its published rules, and the separate C++ replay includes class A. [Official NAS verification and C++ replay](../README.md)

## Replay

First prepare the official NASA captures and the existing PBBS adapter binaries in separate scratch directories using the linked study instructions. Supply a Python with NumPy, Ruby with Numo and Fiddle, Java, and an appropriate ABI-1 Mean-Width shared library. Run the following from the repository root. The driver acquires the common timing lock for each input.

```sh
study=sorting/exact-slot-sort/python/benchmarks/public-workloads/nas/ports
PBBS_MEAN_LIBRARY=/path/to/libmean_width_pair_sort_v1.so python3 "$study/run.py" \
  --root . --pbbs /scratch/pbbs --captures /scratch/nas/capture \
  --scratch /scratch/nas-ports/keys --output /scratch/nas-ports/results
python3 "$study/summarize.py" /scratch/nas-ports/results
```

Run `python3 "$study/summarize.py"` to reanalyze the checked-in raw data. The recorded host was the Apple M1 Pro and macOS 15.7.7 used for the parent studies.
