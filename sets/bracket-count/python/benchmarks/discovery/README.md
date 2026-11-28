# Census-income discovery results

A posting list holds sorted document IDs satisfying one filter. The scalar answer is the exact number of IDs satisfying both filters. Prepared and one-shot callers start with different input representations in this study. [Worked example and interpretation](../../../README.md#what-problem-does-this-solve)

**Bracket Count missed the preregistered screen.** Against the fastest of ten one-shot alternatives on each pair, its median time ratio was 1.539 in worker A and 1.597 in worker B. Neither worker won any of the eight filename groups. Across 199 adjacent pairs, only two triggered the density certificate, four clipped to an empty input and 193 used the fallback. The pilot closed after this census panel. The weather confirmation archive was never fetched or inspected. [Frozen plan](PLAN.md) · [Per-pair answers and routes](results/fixtures.csv)

| Fresh CPython worker | Median candidate time | Median fastest-control time | Median paired ratio | Strict pair wins | Strict group wins | Oracle-checked calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 15.38 µs | 6.63 µs | 1.539 | 9/199 | 0/8 | 1,027,458 |
| B | 14.27 µs | 6.40 µs | 1.597 | 10/199 | 0/8 | 1,095,247 |

The time columns take medians across fixtures separately. The ratio column takes the median after dividing the candidate time by its fastest control **within the same fixture and worker**. The discovery rule required ratios at most 0.90 in both workers and a strict win in every group. All 14,328 batches passed the timer-resolution rule. [Summary](results/summary.csv) · [Group results](results/groups.csv) · [Paired measurements](results/pairs.csv)

## What determined the result

Both density hits were singleton cases. At pair indices 124 and 148, one original operand had just one element and the complete intersection had cardinality one. No measured pair used the certificate on a multi-key interval.

The four-lane NEON intersection was the fastest one-shot rival on 119 pairs in A and 120 in B. Native galloping, the simple 8:1 dispatch and both native ablations led on the other pairs. Removing the density check from Bracket Count gave nearly identical times: the median candidate/control ratios were 0.9994 and 0.9955. The unconditioned scalar merge made a much easier comparison, with ratios of 0.597 and 0.575. [Every named comparator](results/methods.csv)

Bracket Count beat the one-shot PyRoaring construction-plus-query, NumPy intersection and Python set controls on all 199 pairs in both workers. If the caller already held two Roaring bitmaps, the median paired candidate/prepared-PyRoaring ratios were 6.34 and 6.22, with the prepared query faster on 198 of 199 pairs in each worker. These workloads start with different representations. [One-shot and prepared panels](results/methods.csv)

## Why the shortcut is exact

After the endpoint check, only values in the common key interval can belong to the intersection. For a nonempty sorted, distinct array segment with endpoints f and l, there are at most l−f+1 distinct possible values. If its length reaches that bound, it contains every integer in [f,l]. Two bounds queries into the other operand therefore give the cardinality directly. The subtraction and addition use 64-bit unsigned arithmetic even for 32-bit maximum keys. The fallback merges sorted keys or advances exponentially on the longer operand. These statements explain the algorithm. The native implementation was checked by differential tests. [Native kernel and controls](counts.cpp)

## What was measured

The 199 pairs are overlapping numerical neighbors among all 200 upstream census-income sets, with individual set sizes from 1 to 197,539. Pair i uses files i and i+1; it shares one operand with the next pair. The two workers are separate processes on one battery-powered Apple M1 Pro, with no cache flush, frequency lock or randomized independent dataset. Each round shuffled pair order and then method order. Each native call fetched both buffer addresses inside the timer. The Python set, NumPy and one-shot bitmap controls incurred their actual conversions or materializations inside the timed region. Only the prepared bitmap panel reused an index. All counts returned a scalar. The code times the public CPython call boundary on already packed, sorted, distinct arrays and excludes parsing, sorting and validating arbitrary input. [Worker, schedule and oracle](study.py) · [Compiler and runtime record](results/environment.json)

All 12 implementations matched the Python set oracle on 4,096 exhaustive pairs from a six-value alphabet and on 137 additional boundary, skewed and random cases. These 50,796 pretiming comparisons exercised every route and checked input preservation. The workers separately computed all archive fixture answers and checked every timed invocation. The offline analyzer can recompute the 200 member hashes and all 199 complete cardinalities from the independently fetched ZIP. [Member digests](results/members.csv) · [Raw worker A](results/worker-A.csv.gz) · [Raw worker B](results/worker-B.csv.gz)

The dataset authors provide census-income.zip as a public benchmark. This study uses the original text members and a specifically chosen adjacency query workload; it does not reproduce a published upstream aggregate score. The repository includes no source coordinates. [Dataset repository at the measured revision](https://github.com/RoaringBitmap/real-roaring-datasets/tree/929d8088817840f43ffaa8592b49373b5a2d43b2) · [Original bitmap study](https://arxiv.org/abs/1402.6407)

## Reproduce

From this directory, Python 3.9+ with the standard library can verify every randomized schedule row, all resolution flags and the published numerical tables from the two raw files:

```sh
python3 analyze.py results --verify
```

To check the original operands and rerun the discovery on a comparable Apple host, use CPython 3.12, clang++ with C++20, and an available POSIX file lock. The result directory must be fresh. If other timing studies run on the host, supply the same lock path to each.

```sh
scratch=$(mktemp -d)
python3.12 -m venv "$scratch/venv"
py="$scratch/venv/bin/python"
"$py" -m pip install --only-binary=:all: numpy==2.5.5 pyroaring==1.2.0
"$py" study.py fetch --archive "$scratch/census-income.zip"
"$py" analyze.py results --verify --archive "$scratch/census-income.zip"
"$py" study.py run --archive "$scratch/census-income.zip" --build-dir "$scratch/build" \
    --lock "$scratch/host-timing.lock" --out "$scratch/new-results"
"$py" analyze.py "$scratch/new-results"
```

The preregistration was published in commit `1989927694299165f38351425a354a0cd2bcfe0e`. The complete measurement worker and native controls were published before timing in `a133b0b87be714e0416b8b698035fd3c1f2c1543`. [Preregistration](https://github.com/xdlbx/algorithms/commit/1989927694299165f38351425a354a0cd2bcfe0e) · [Frozen implementation](https://github.com/xdlbx/algorithms/commit/a133b0b87be714e0416b8b698035fd3c1f2c1543)
