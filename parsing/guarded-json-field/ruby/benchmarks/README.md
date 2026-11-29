# Reproduce the event-count study

Build the [Ruby adapter](../README.md#source-usage) first. The following commands assume this benchmarks directory, an exported `GUARDED_JSON_LIBRARY` and the same shell variable `cache` used for the build. Apple M1 Pro, macOS 15.7.7, CRuby 4.0.6, JSON 2.18.0, Apple Clang 17.0.0, Python 3.9.6 and Lean 4.36.0 were used for the published measurements. Each native entry includes one Ruby Fiddle call per group. The standard JSON entry calls the Ruby extension once per line.

~~~sh
curl -fsSL https://data.gharchive.org/2025-02-03-0.json.gz -o "$cache/discovery.gz"
python3 prepare.py discovery "$cache/discovery.gz" "$cache/groups" > "$cache/oracle.json"
ruby --disable-yjit ../test/guarded_json_test.rb
ruby --yjit ../test/guarded_json_test.rb
# With the rspec gem installed:
rspec ../spec/event_dashboard_spec.rb
lean ../../GuardedJSONField.lean
for mode in disable-yjit yjit; do
  for seed in 71821 71822; do
    ruby --"$mode" run.rb "$cache/groups" "$cache/oracle.json" "$seed" > "$cache/$mode-$seed.csv"
  done
done
python3 summarize.py "$cache/oracle.json" "$cache/"*7182?.csv
~~~

For the ARM64 refinement, build the additional kernel and repeat the tests and timing with the following commands. It checks the scalar tails and every newline inside a 64-byte block. The three NEON methods share exactly the same line enumerator.

~~~sh
c++ -std=c++17 -fPIC -shared -O3 -DNDEBUG ../ext/refined.cpp -o "$cache/refined.so"
export GUARDED_REFINEMENT_LIBRARY="$cache/refined.so"
ruby --disable-yjit ../test/guarded_json_test.rb
ruby --yjit ../test/guarded_json_test.rb
for mode in disable-yjit yjit; do
  for seed in 92821 92822; do
    ruby --"$mode" run.rb "$cache/groups" "$cache/oracle.json" "$seed" > "$cache/$mode-$seed.csv"
  done
done
python3 summarize.py --refinement "$cache/oracle.json" "$cache/"*9282?.csv
~~~

The public GH Archive file is distributed by its publisher. This repository contains aggregate counts, timing rows and original code. The build uses its three dependencies under their respective upstream licenses. Search verification calls RapidJSON SAX, with a nonrecursive lexical fallback on library errors on valid JSON. The simdjson result includes allocation and copying into a padded string, streaming iteration and decoded keys. The runner also checks a strict streaming entry for every group to rule out silent replacement by the fallback.

Sparser's published search routine uses libc `memchr` and `memmem`. Build-time extraction compiles that function, its fixed limits and its types unchanged, leaving out an unused x86-specific optimizer. Two fixed searches cover a raw query prefix and a backslash. A callback verifies each survivor with the exact walker and excludes duplicates. The fused raw-union control checks the alternative in one pass. This tests a fixed Sparser schedule. No adaptive Sparser calibration or Mison implementation was timed. [Upstream Sparser search source](https://github.com/stanford-futuredata/sparser/blob/2be82e3d59a4c0e1d39eaf21b116ab2439f4ce7d/sparser/sparser.h)

[First protocol](PLAN.md) · [Refinement protocol](REFINEMENT.md) · [Oracle and decompression](discovery-oracle.json) · [First raw timings](discovery/) · [Refinement raw timings](refinement/) · [Newline-only diagnostics](newline/)
