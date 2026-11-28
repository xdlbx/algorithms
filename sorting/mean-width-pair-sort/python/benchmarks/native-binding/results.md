# Paired binding measurements

Each row summarizes five measured permutations. Time is the median in nanoseconds per key. The library column names the quickest measured library control for the same input and output container. Ratios are medians of per-input control time divided by FFI Mean-Width time. Above one favors Mean-Width. The standard-sort column uses C++ std::sort through the same ABI.

Outside ABI is the median share of each candidate’s end-to-end elapsed time spent outside its timed FFI invocation. In ordinary containers it includes both conversions, in-place replacement and wrapper overhead. The ABI interval includes copies into and out of the C++ vector. Both measurements include timer overhead.

## Python · ordinary list

| Input | Keys | FFI ns/key | Best library | Library / FFI | C++ std / FFI | Pure / FFI | Outside ABI |
|---|---:|---:|---|---:|---:|---:|---:|
| Meter seconds | 65,536 | 41.53 | NumPy heap | 1.48× | 1.94× | 2.97× | 89.2% |
| Meter voltage | 65,536 | 65.75 | NumPy histogram / stable | 0.57× | 1.05× | 1.81× | 48.1% |
| Stride three | 65,536 | 41.21 | NumPy histogram / stable | 1.34× | 1.97× | 3.06× | 90.8% |
| Uniform uint64 | 65,536 | 86.33 | NumPy heap | 0.68× | 0.94× | 2.52× | 45.6% |
| Skew + outliers | 65,536 | 55.56 | NumPy quick | 0.81× | 0.99× | 2.55× | 64.7% |
| Meter seconds | 262,144 | 39.97 | NumPy heap | 1.55× | 2.17× | 3.58× | 87.8% |
| Meter voltage | 262,144 | 64.46 | NumPy histogram / stable | 0.56× | 0.99× | 1.85× | 50.1% |
| Stride three | 262,144 | 48.14 | NumPy histogram / stable | 1.28× | 1.96× | 3.23× | 90.7% |
| Uniform uint64 | 262,144 | 94.00 | NumPy quick | 0.72× | 0.98× | 2.58× | 43.9% |
| Skew + outliers | 262,144 | 64.38 | NumPy heap | 0.79× | 0.97× | 2.33× | 67.4% |

## Python · prebuilt uint64 ndarray

| Input | Keys | FFI ns/key | Best library | Library / FFI | C++ std / FFI | Pure / FFI | Outside ABI |
|---|---:|---:|---|---:|---:|---:|---:|
| Meter seconds | 65,536 | 4.44 | NumPy quick | 5.48× | 10.10× | — | 0.8% |
| Meter voltage | 65,536 | 33.25 | NumPy histogram / stable | 0.12× | 1.00× | — | 0.1% |
| Stride three | 65,536 | 7.25 | NumPy histogram / stable | 2.83× | 6.31× | — | 0.7% |
| Uniform uint64 | 65,536 | 49.04 | NumPy heap | 0.51× | 0.92× | — | 0.1% |
| Skew + outliers | 65,536 | 19.86 | NumPy heap | 0.33× | 0.92× | — | 0.2% |
| Meter seconds | 262,144 | 4.91 | NumPy heap | 5.41× | 10.98× | — | 0.3% |
| Meter voltage | 262,144 | 32.39 | NumPy histogram / stable | 0.14× | 1.00× | — | 0.1% |
| Stride three | 262,144 | 5.25 | NumPy histogram / stable | 3.58× | 9.63× | — | 0.2% |
| Uniform uint64 | 262,144 | 52.01 | NumPy heap | 0.49× | 0.97× | — | 0.0% |
| Skew + outliers | 262,144 | 19.53 | NumPy quick | 0.35× | 0.95× | — | 0.1% |

## Ruby · ordinary Array

| Input | Keys | FFI ns/key | Best library | Library / FFI | C++ std / FFI | Pure / FFI | Outside ABI |
|---|---:|---:|---|---:|---:|---:|---:|
| Meter seconds | 65,536 | 41.70 | Array#sort! | 2.26× | 2.08× | 4.35× | 91.8% |
| Meter voltage | 65,536 | 72.42 | Ruby tally | 0.40× | 1.02× | 0.80× | 53.5% |
| Stride three | 65,536 | 61.07 | Numo sort | 1.76× | 1.72× | 4.24× | 95.0% |
| Uniform uint64 | 65,536 | 99.69 | Numo sort | 1.10× | 1.04× | 4.45× | 52.7% |
| Skew + outliers | 65,536 | 77.15 | Ruby tally | 0.79× | 1.01× | 2.60× | 72.2% |
| Meter seconds | 262,144 | 44.27 | Numo sort | 2.37× | 2.04× | 4.07× | 88.6% |
| Meter voltage | 262,144 | 71.50 | Ruby tally | 0.34× | 0.98× | 0.82× | 54.2% |
| Stride three | 262,144 | 61.27 | Numo sort | 1.83× | 1.74× | 4.47× | 93.2% |
| Uniform uint64 | 262,144 | 121.08 | Numo sort | 1.10× | 1.08× | 4.26× | 56.9% |
| Skew + outliers | 262,144 | 107.59 | Ruby tally | 0.59× | 0.81× | 2.02× | 80.7% |

## Ruby · prepacked mutable bytes

| Input | Keys | FFI ns/key | Best library | Library / FFI | C++ std / FFI | Pure / FFI | Outside ABI |
|---|---:|---:|---|---:|---:|---:|---:|
| Meter seconds | 65,536 | 3.40 | Numo sort | 17.13× | 13.52× | — | 0.9% |
| Meter voltage | 65,536 | 33.81 | Numo sort | 1.08× | 1.00× | — | 0.1% |
| Stride three | 65,536 | 5.10 | Numo sort | 13.38× | 8.46× | — | 0.4% |
| Uniform uint64 | 65,536 | 48.25 | Numo sort | 1.24× | 0.97× | — | 0.1% |
| Skew + outliers | 65,536 | 20.10 | Numo sort | 0.95× | 0.91× | — | 0.2% |
| Meter seconds | 262,144 | 4.59 | Numo sort | 14.92× | 10.96× | — | 0.2% |
| Meter voltage | 262,144 | 32.03 | Numo sort | 1.16× | 0.98× | — | 0.0% |
| Stride three | 262,144 | 4.86 | Numo sort | 13.68× | 10.45× | — | 0.2% |
| Uniform uint64 | 262,144 | 51.67 | Numo sort | 1.26× | 0.96× | — | 0.0% |
| Skew + outliers | 262,144 | 20.05 | Numo sort | 0.99× | 0.93× | — | 0.1% |

The Ruby byte-string comparison charges Numo for importing and exporting the binary storage. Its own prebuilt NArray measurements are listed separately in the CSV. The raw files provide every control, route, method order and fixture hash.

[Numeric summary](summary.csv) · [Python observations](python.csv) · [Ruby observations](ruby.csv)
