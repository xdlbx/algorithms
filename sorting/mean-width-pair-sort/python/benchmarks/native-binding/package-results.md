# Native package performance

These timings use the public ABI-1 loader in each language. Each row measures a whole ordinary list or Array call with private encoding, checked uint64 conversion and in-place writeback. The five paired observations include the same builtins, third-party libraries, diagnostic bridge and pure port on identical input. Times are medians in nanoseconds per key. Ratios are median paired control time divided by public native time.

## Python

| Input | Keys | Public ns/key | Fastest library | Library / public | Pure / public | Diagnostic / public |
|---|---:|---:|---|---:|---:|---:|
| Meter seconds | 65,536 | 28.54 | NumPy quick | 1.95× | 4.26× | 1.30× |
| Meter voltage | 65,536 | 53.99 | NumPy histogram / stable | 0.65× | 2.00× | 1.22× |
| Stride three | 65,536 | 35.46 | NumPy histogram / stable | 1.42× | 3.44× | 1.10× |
| Uniform uint64 | 65,536 | 82.26 | NumPy quick | 0.75× | 2.54× | 1.04× |
| Skew + outliers | 65,536 | 48.37 | NumPy heap | 0.87× | 2.94× | 1.14× |
| Meter seconds | 262,144 | 28.94 | NumPy quick | 2.10× | 4.88× | 1.37× |
| Meter voltage | 262,144 | 52.04 | NumPy histogram / stable | 0.74× | 2.24× | 1.29× |
| Stride three | 262,144 | 38.11 | NumPy histogram / stable | 1.55× | 3.89× | 1.16× |
| Uniform uint64 | 262,144 | 92.73 | NumPy quick | 0.74× | 2.59× | 1.04× |
| Skew + outliers | 262,144 | 53.80 | NumPy heap | 0.90× | 2.69× | 1.14× |

## Ruby

| Input | Keys | Public ns/key | Fastest library | Library / public | Pure / public | Diagnostic / public |
|---|---:|---:|---|---:|---:|---:|
| Meter seconds | 65,536 | 63.42 | Array#sort! | 1.44× | 2.78× | 0.65× |
| Meter voltage | 65,536 | 92.33 | Ruby tally | 0.33× | 0.62× | 0.77× |
| Stride three | 65,536 | 126.50 | Numo sort | 0.87× | 2.06× | 0.51× |
| Uniform uint64 | 65,536 | 172.47 | Numo sort | 0.63× | 2.60× | 0.59× |
| Skew + outliers | 65,536 | 141.31 | Ruby tally | 0.43× | 1.52× | 0.55× |
| Meter seconds | 262,144 | 63.83 | Numo sort | 1.63× | 2.90× | 0.68× |
| Meter voltage | 262,144 | 92.98 | Ruby tally | 0.26× | 0.63× | 0.75× |
| Stride three | 262,144 | 148.96 | Numo sort | 0.81× | 1.97× | 0.59× |
| Uniform uint64 | 262,144 | 204.26 | Numo sort | 0.70× | 2.56× | 0.65× |
| Skew + outliers | 262,144 | 183.99 | Ruby tally | 0.35× | 1.23× | 0.57× |

The standard-library Python loader uses array('Q') and ctypes. Ruby validates Integer types and the unsigned bounds before packing. The diagnostic instead uses NumPy conversion in Python and accepts prevalidated Ruby fixture keys. All reported benchmarks used the same little-endian arm64 host. Detailed fixture methods and reproduction instructions are in the [study description](README.md).

[Exact values](package-summary.csv) · [Python observations](package-python.csv) · [Ruby observations](package-ruby.csv)
