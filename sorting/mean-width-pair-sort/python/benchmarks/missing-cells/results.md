# Mean-width companion timings

Median ns/key across five measured shuffled inputs per case. Each cell compares Mean-Width Pair Sort with the quickest noncandidate baseline accepting and returning the same container type. The baseline/candidate ratio exceeds one when the candidate finished sooner. Typed-only NumPy and Numo times are in comparison.csv.

| Language | Workload | Mean-width | Baseline | Baseline ns/key | Ratio | Fast paths |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| C++ | UCI seconds | 2.65 | `lsd-radix` | 3.91 | 1.47× | 5/5 |
| C++ | Tight jitter | 6.93 | `lsd-radix` | 3.73 | 0.54× | 5/5 |
| C++ | Outlier | 43.80 | `lsd-radix` | 11.86 | 0.27× | 0/5 |
| Java | UCI seconds | 3.88 | `byte-lsd-radix` | 3.90 | 1.01× | 5/5 |
| Java | Tight jitter | 9.43 | `byte-lsd-radix` | 4.06 | 0.43× | 5/5 |
| Java | Outlier | 46.52 | `byte-lsd-radix` | 11.93 | 0.26× | 0/5 |
| Rust | UCI seconds | 3.30 | `matched-bucket` | 4.61 | 1.40× | 5/5 |
| Rust | Tight jitter | 6.90 | `radsort-0.1.1` | 4.75 | 0.69× | 5/5 |
| Rust | Outlier | 10.70 | `radsort-0.1.1` | 8.63 | 0.81× | 0/5 |
| Python | UCI seconds | 125.45 | `numpy-quicksort-list-roundtrip` | 56.48 | 0.45× | 5/5 |
| Python | Tight jitter | 151.43 | `numpy-heapsort-list-roundtrip` | 57.29 | 0.38× | 5/5 |
| Python | Outlier | 197.19 | `numpy-quicksort-list-roundtrip` | 53.47 | 0.27× | 0/5 |
| Ruby | UCI seconds | 176.12 | `ruby-array-sort` | 89.10 | 0.51× | 5/5 |
| Ruby | Tight jitter | 341.37 | `numo-uint64-array-roundtrip` | 140.85 | 0.41× | 5/5 |
| Ruby | Outlier | 96.60 | `ruby-prescan-array-sort` | 91.05 | 0.94× | 0/5 |
