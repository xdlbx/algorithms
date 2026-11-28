# Cadence fold on recorded workloads in Ruby

The shared [study guide](../../../python/benchmarks/recorded-holdout/README.md) documents the source files, independent oracle, fixed method panel, commands, runtime versions, primary decisions and Cython/VM supplements. The Ruby worker loads the public methods from the same checkout and verifies every returned count. Primary plain CRuby measurements use two fresh workers in each stage. YJIT, ZJIT and JRuby each use one worker at one preselected setting per source and stage.

```sh
ruby test_controls.rb
python3 ../../../python/benchmarks/recorded-holdout/run.py --mode cruby --lock /tmp/peak-cadence-timing.lock -- ruby --disable-yjit
```

[Raw Ruby timing batches](results) · [Paired comparison summary](../../../python/benchmarks/recorded-holdout/summary.csv)
