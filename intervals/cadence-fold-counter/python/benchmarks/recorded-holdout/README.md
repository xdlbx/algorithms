# Cadence fold on recorded workloads in Python and Ruby

The [protocol](PLAN.md) fixes every source, query, method and runtime panel. Check the [candidate-to-fastest-control summary](summary.csv), [paired source-group timings](pairs.csv) and [two-worker decisions](decision.csv). The official Python and Ruby functions use record-peak excursions (`excursion-fold`). The simpler `run-fold` method groups consecutive nonnegative local deficits; its separate summary includes the public candidate among its competitors.

## Recorded results

The public record-peak function qualified on 0 of 12 source/width/capacity settings in either primary runtime. It won 24 of 344 paired complete-source-group measurements on CPython and 15 of 344 on plain CRuby across the two workers. Each denominator counts repeated measurements of the same physical input in each worker. Every candidate/fastest comparison was timer-resolved. The lowest median ratio across the 48 complete-group worker/stage/settings was 0.9714 for CPython and 0.9883 for CRuby. Both were at meter width 61, capacity 1, with the five complete confirmation months. The simpler run-only competitor also had zero qualifying settings.

| Supplement, one worker | Source-group wins / measured complete groups | Passing stage/settings |
|---|---:|---:|
| PyPy | 0/43 | 0/6 |
| Cython | 6/43 | 0/6 |
| YJIT | 2/43 | 0/6 |
| ZJIT | 0/43 | 0/6 |
| JRuby | 3/43 | 0/6 |

These counts describe measurements of the public record-peak algorithm against all 17 competitors. The 18 output files contain 16,632 validated timing batches. Each raw file additionally retains the short meter group whenever its stage and width are selected.

## Data and execution

Regenerate the original input vectors with the [public archive recipe](../prior/README.md). All commands below run from this directory. Use the same lock path for every active timing process. Raw rows contain elapsed nanoseconds for the entire batch, call counts, the method order and the independently verified result. All measured invocations are exact, full-array queries with fresh local state. Each runtime receives randomized method and fixture orders within a worker, and each primary runtime receives two independent worker orders.

```sh
python3 test_controls.py
ruby ../../../ruby/benchmarks/recorded-holdout/test_controls.rb
python3 run.py --mode cpython --lock /tmp/peak-cadence-timing.lock -- python3
python3 run.py --mode cruby --lock /tmp/peak-cadence-timing.lock -- ruby --disable-yjit
python3 run.py --mode pypy --lock /tmp/peak-cadence-timing.lock -- pypy3
python3 run.py --mode yjit --lock /tmp/peak-cadence-timing.lock -- ruby --yjit
python3 run.py --mode zjit --lock /tmp/peak-cadence-timing.lock -- ruby --zjit
python3 run.py --mode jruby --lock /tmp/peak-cadence-timing.lock -- jruby
```

For Cython use a virtual environment containing setuptools and Cython, plus a working C compiler. This builds all eight compared Python modules, with generic Python integer semantics and Python lists. The worker checks that every timed implementation imports the compiled extension. Finish by summarizing both languages together.

```sh
python3 -m venv /tmp/cadence-cython-tools
/tmp/cadence-cython-tools/bin/pip install setuptools Cython==3.3.2
/tmp/cadence-cython-tools/bin/python build_cython.py /tmp/cadence-ext
CADENCE_REPO="$(cd ../../../../.. && pwd)" CADENCE_EXTENSIONS=/tmp/cadence-ext \
  python3 run.py --mode cython --lock /tmp/peak-cadence-timing.lock -- /tmp/cadence-cython-tools/bin/python
python3 summarize.py
```

Pass `--fixtures PATH` before the interpreter separator if building fixtures elsewhere. CPython and CRuby cover all 176 queries in each of two workers. The other five modes cover 44 queries each, comprising one preselected width and capacity per source in a single independent worker per stage. Timed workers run fresh, use the same synthetic warmup and validate the correct output on every timed call. The method IDs, timed code and original plan have [premeasurement digests](FREEZE.sha256). Test corpus counts include 5,292 small exhaustive cases and 500 large-width/unsigned-extreme cases per language.

## Host and measurements

Apple M1 Pro, arm64, macOS 15.7.7. Environments were CPython 3.12.13, PyPy 8.0.1 (Python 3.12.15), Cython 3.3.2 on CPython 3.12.13, and CRuby 4.0.6 in plain, YJIT and ZJIT modes. JRuby 10.1.3.0 ran on OpenJDK 25.0.5.1. The per-call cost includes interpreter dispatch, comparison to the frozen answer and loop overhead. Sub-microsecond calls require at least 16 iterations and 20,000 ns in their recorded batch to count as resolved. Timing one machine and multiple VM configurations does not replace observing independent input groups. The short August 2008 meter trace remains a separate diagnostic.

[Python raw timings](results) · [Ruby driver and raw timings](../../../ruby/benchmarks/recorded-holdout) · [Exact answers](../prior/fixtures/answers.csv)
