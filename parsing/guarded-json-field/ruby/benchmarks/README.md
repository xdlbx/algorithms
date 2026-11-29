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

## Fresh March and October replication

On ARM64 macOS the Rust controls call the NOSJ 0.2.2 parser used by the NOSJ Ruby gem. One native call per buffer includes LF scanning and decoded-string comparison. Rust 1.97 and the checked-in Cargo lockfile reproduce the control build. Keep the two previously exported C++ library paths. [Frozen protocol](REPLICATION.md) · [March and October results](replication/)

~~~sh
CARGO_TARGET_DIR="$cache/nosj-target" RUSTFLAGS="-C target-cpu=native" \
  cargo build --release --locked --manifest-path nosj/Cargo.toml
export GUARDED_NOSJ_LIBRARY="$cache/nosj-target/release/libguarded_json_nosj_control.dylib"
ruby --disable-yjit ../test/guarded_json_test.rb
ruby --yjit ../test/guarded_json_test.rb
curl -fL https://data.gharchive.org/2025-03-08-12.json.gz -o "$cache/march.gz"
python3 prepare.py march "$cache/march.gz" "$cache/march" > "$cache/march-oracle.json"
ruby validate_groups.rb "$cache/march" "$cache/march-oracle.json"
for mode in disable-yjit yjit; do
  for seed in 310047 310049; do
    ruby --"$mode" run.rb "$cache/march" "$cache/march-oracle.json" "$seed" > "$cache/march-$mode-$seed.csv"
  done
done
python3 summarize.py --replication "$cache/march-oracle.json" "$cache"/march-*.csv
~~~

Both March workers passed in each Ruby mode, so October confirmation ran. Repeat the commands with phase `october`, [the October gzip](https://data.gharchive.org/2025-10-15-18.json.gz), and seeds 1015047 and 1015049. Both October workers failed in each mode. The summaries include each worker's reported 1,000 ns clock resolution and the median conservative ratio for every group. To reproduce the observed ID widths, run the diagnostic over the previously verified local groups.

~~~sh
python3 opening_widths.py "$cache/march-oracle.json" "$cache/march" \
  "$cache/october-oracle.json" "$cache/october"
~~~

## Two-width diagnostic

Build the follow-up library with the same C++ flags as the fixed guard. Run the shared corpus, verify all five diagnostic entries, then run the two-worker loop on each of the two observed hours using the frozen diagnostic seeds. Select `--dual-width` when summarizing. Unset `GUARDED_DUAL_LIBRARY` to return to the replication runner. [Protocol](DUAL_WIDTH.md) · [Measurements](dual-width/) · [Refinement evidence](REFINEMENT_LOG.md)

~~~sh
c++ -std=c++17 -fPIC -shared -O3 -DNDEBUG dual_width.cpp -o "$cache/dual_width.so"
export GUARDED_DUAL_LIBRARY="$cache/dual_width.so"
ruby --disable-yjit ../test/guarded_json_test.rb
ruby --yjit ../test/guarded_json_test.rb
ruby validate_groups.rb "$cache/march" "$cache/march-oracle.json"
ruby validate_groups.rb "$cache/october" "$cache/october-oracle.json"
~~~
