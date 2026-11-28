# NASA Integer Sort on one CPU thread

## Official benchmark

NASA’s NAS Parallel Benchmarks 3.4.4 OpenMP Integer Sort (IS) runs ten ranking iterations. On Classes S, W and A its unchanged reference passed fifty partial-rank checks and a final sorted-order check per class. These are local reference runs with one OpenMP thread. NASA defines the class sizes and provides the implementation. [NASA release page](https://www.nas.nasa.gov/software/npb.html) · [NASA problem sizes](https://www.nas.nasa.gov/software/npb_problem_sizes.html) · [Reference run data](results/official.csv)

| Class | Keys | Key domain size | Seconds as printed | Million keys ranked/s |
|---|---:|---:|---:|---:|
| S | 65,536 | 2,048 | 0.00 | 460.20 |
| W | 1,048,576 | 65,536 | 0.02 | 637.98 |
| A | 8,388,608 | 524,288 | 0.16 | 522.57 |

The reference initializes its generator and buffers and runs an untimed warmup. Its score covers ten calls to the ranking kernel, including the partial checks. It reconstructs a sorted array only after the timer stops. Class S’s elapsed time rounds to hundredths in its report. [Class S transcript](results/official-S.txt) · [Class W](results/official-W.txt) · [Class A](results/official-A.txt)

## Sorting the same keys

A second build instruments the pinned C source. In each of the ten measured iterations it writes every key immediately after the reference’s two input updates, the five indexed test keys and NASA’s adjusted expected ranks. It also exports the final sorted sequence after the original full verification. The speed figures above use the separate, unchanged executable. The files represent thirty fixed inputs; successive iterations in a class share almost all their keys. [Instrumentation](prepare.py) · [Fixture hashes](results/manifest.csv) · [Partial ranks](results/expected-ranks.csv)

The C++ study widens each captured unsigned 32-bit encoding to a 64-bit value without changing its value. Eleven serial methods receive identical mutable vectors and produce complete sorted outputs. The timed region includes extrema scans, allocations, placement attempts, fallback and writing the output. The driver excludes fixture loading, widening, copying, validation and method-order generation. For each class it warms each method on iteration 1, then runs three timed blocks on each of ten inputs. It shuffles method order in every block with seed 344196601 and records the order. Repeated blocks measure the same data, so these observations do not estimate variation across independent random datasets. [C++ timed loop](replay.cpp) · [Individual calls](results/timings.csv)

Every method output is compared element for element to a separately sorted reference and checked by lower bound against all five NASA ranks. On iteration ten the driver also compares its whole reference to the original NASA final output. All six controls implement the same unsigned full-output contract. They include libc++ `std::sort`, Highway 1.4.0 VQSort, Ska radix, an adaptive byte radix, and direct bounded counting with machine-word or 32-bit counters. The two histograms infer the minimum and maximum, allocate if the domain has at most four counters per input key, and otherwise use comparison sorting. The 32-bit control delegates to the machine-word implementation for arrays longer than UINT32_MAX. Every method measures its own work buffers within the call. [Shared C++ controls](../../../../cpp/benchmarks/README.md) · [Summary](results/summary.csv)

## Study results

All 450 timed candidate calls selected their fallback. Exact Slot and One Spill failed their range check. Twin Bucket, Any Spacing and Mean Width encountered a bucket collision. The bounded 32-bit-counter histogram had the lowest median of the six controls in every class.

| Class | Fastest control, median ms | Fastest candidate, median ms | Range of paired control/candidate medians over all five |
|---|---:|---|---:|
| S | 0.0560 | One Spill, 2.036 | 0.02745–0.02780 |
| W | 1.247 | Exact Slot, 47.126 | 0.02642–0.02655 |
| A | 13.968 | One Spill, 447.383 | 0.03085–0.03106 |

Ratios below one favor the control. Each ratio uses paired calls in the same input and repetition, against the control with the lowest marginal median in that class. No candidate beat that control in any of its 30 matched calls per class. All 990 timed outputs and their 4,950 rank probes passed. [Every candidate and control](results/summary.csv)

This C++ study measures elapsed time per complete sort. NASA’s reference measures the throughput of its own ranking kernel under its benchmark rules. The C++ measurements carry no official NPB score. The classes here have many more observations than possible key values, a setting favorable to direct counting. The timings describe this host, compiler and contract.

## Reproduce

From the repository root, use Python 3, a C/C++20 toolchain, make, tar, and an OpenMP runtime. This run used Apple M1 Pro, macOS 15.7.7, Apple Clang 17.0.0 (clang-1700.0.13.5), libc++ and Homebrew libomp 23.1.2. The C reference used `-O3 -Xpreprocessor -fopenmp`, one thread and `OMP_DYNAMIC=FALSE`. The C++ build used `-O3 -DNDEBUG -std=c++20 -mcpu=native`. Set `LIBOMP_PREFIX` to select an existing Apple OpenMP runtime. On Linux the preparation defaults to `gcc -O3 -fopenmp`; the replay honors `CXX`. The saved measurements come from macOS.

```sh
study=sorting/exact-slot-sort/python/benchmarks/public-workloads/nas
build=$(mktemp -d)
export PYTHONDONTWRITEBYTECODE=1
python3 "$study/prepare.py" --repo . --build "$build" --results "$build/results"
diff "$study/results/manifest.csv" "$build/results/manifest.csv"
diff "$study/results/expected-ranks.csv" "$build/results/expected-ranks.csv"
python3 "$study/run.py" --repo . --build "$build" --results "$build/results"
python3 "$study/summarize.py" "$build/results"
```

To regenerate the complete statistical table offline from the archived individual calls, copy `results/timings.csv` into an empty directory, run `python3 "$study/summarize.py" DIRECTORY` and compare its `summary.csv` with the included table.

The two run scripts acquire the existing host timing lock for their timed work. The fixture manifest hashes 30 inputs and three sorted outputs in little-endian 32-bit encoding. Rerunning can change timings. The public algorithm and control headers used for these measurements match repository commit `63bc7a93e7c3dac07ce7f686d8ca03a3a8b33bc2`. The benchmark driver uses the Highway archive pinned by the shared benchmark and checks its SHA-256 before compiling. A predownloaded NASA archive may be supplied with `prepare.py --archive PATH`.

## Source and reuse

NASA Ames Research Center’s NAS Parallel Benchmarks Group distributes NPB 3.4.4. The header of `NPB3.4-OMP/IS/is.c` credits M. Yarrow and H. Jin, permits use, copying, distribution and modification with or without a fee, requests attribution to NAS Parallel Benchmarks 3.4 for derived works, and disclaims warranty. The scripts download the upstream archive and verify SHA-256 `1ae219398e02a0a79ad51b7460fcffbf7b5df83a69d5d3d3a9dc2d8acf523549` before extraction. This directory includes the recorder and replay, metadata and transcripts; generated binary key files stay in the scratch build directory. [Official NPB 3.4.4 source archive](https://www.nas.nasa.gov/assets/npb/NPB3.4.4.tar.gz)
