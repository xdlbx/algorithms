# Reproduce the discovery screen

Use CPython 3.12.13 with PyArrow 26.0.1, DuckDB 2.0.1 and NumPy 2.5.5. Recorded workers ran serially on macOS ARM64 with one query thread. Build once from the parent language folder, verify correctness, then measure from a warm process. The C dynamic library is a local build product.

```sh
cd aggregation/dictionary-count/python
clang -O3 -std=c11 -Wall -Wextra -Werror -fPIC -shared kernels.c -o kernels.so
python -m unittest -v
curl -fLO 'https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet'
for worker in 1 2 3; do
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python benchmarks/run.py yellow_tripdata_2024-01.parquet ./replay "$worker" || break
done
python benchmarks/summarize.py ./replay
```

The driver rejects a file with the wrong SHA-256 digest. It loads the source outside timing, checks every complete result, shuffles the methods within each paired round, and retains one elapsed time per Python call. Each worker metadata file identifies the input, slices, counts, seeds, import duration, clock and hashes of the measured sources and binary. The raw integer and prepared Arrow boundaries answer different caller questions. Replaying the summary requires only the Python standard library.

[Public preregistration](PREREGISTRATION.md) · [Recorded workers](discovery/) · [Primary study](../../README.md)

For the two-worker follow-up, run `benchmarks/diagnostic.py` with the same file and output directory, once with worker 1 and once with worker 2. Then run `python benchmarks/summarize_diagnostic.py ./replay`. The diagnostic includes an encoding-only phase and two metadata shortcuts. [Frozen diagnostic](DIAGNOSTIC.md) · [Diagnostic ratios](discovery/diagnostic-summary.csv)

Run `python benchmarks/test_diagnostic.py` to recheck the 540 small shortcut queries. Run `python benchmarks/startup.py` for separate process-launch-to-native-ready measurements. Both commands run from the parent Python folder.
