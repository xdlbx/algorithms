# Phase Window Counter in Ruby

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#phase-window-counter)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On the first held-out month of the UCI household-meter study (256 readings, 61-second bins, capacity one), Phase Window took 364.2 µs per query. The fastest tested alternative on that month, the bitset counter, took 38.825 µs. None of the eight public query settings qualified in Ruby.
>
> [Bitset counter code](baselines.rb#L47) · [Timings](../python/benchmarks/public-workloads/results/paired.csv) · [All eight settings](../python/benchmarks/public-workloads/results/summary.csv)
<!-- /performance-verdict -->

For a meter report with a per-bin cap, this function counts how many clock offsets work across all recorded readings. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

[Algorithm guide](../README.md) · [Research paper](../Phase-Window-Counter.pdf)

## Overview and API

Supply keys in ascending unsigned order. The function reads the input and returns the number of valid integer phases. Width must be positive and fit in an unsigned 64-bit word. Capacity must be a positive integer. A spacing-preserving integer translation can represent signed positions when translated endpoints fit in uint64.

Run these commands from this language directory with Ruby 2.7 or newer.

## Source usage

Start `irb -Ilib` and run the example. The source file is also loadable with `require_relative 'lib/phase_window_counter'` from a script in this directory.

```ruby
require 'phase_window_counter'
raise unless PhaseWindowCounter.count([0, 1], 4, 1) == 1
```

### Install from GitHub

Add this dependency to your application’s `Gemfile`. Bundler selects `phase-window-counter` from the nested gemspecs at the pinned revision.

```ruby
source "https://rubygems.org"
gem "phase-window-counter", git: "https://github.com/xdlbx/algorithms.git",
  ref: "7d0fbc028d0c8607f3c45bdff8980532f45ac1fb", glob: "*/*/ruby/*.gemspec"
```

Run Bundler and call the gem from your application directory. Commit its `Gemfile.lock` to keep the resolved revision.

```sh
bundle install
bundle exec ruby -rphase_window_counter -e 'raise unless PhaseWindowCounter.count([0, 1], 3, 1) == 1'
```

## Local package usage

Build the gem from this checkout and install it into a temporary gem home. Start `irb` in the same shell and use the example above.

```sh
export GEM_HOME=$(mktemp -d)
export GEM_PATH="$GEM_HOME"
gem build phase-window-counter.gemspec --output "$GEM_HOME/phase-window-counter-0.1.0.gem"
gem install --local "$GEM_HOME/phase-window-counter-0.1.0.gem" --no-document
```

The local gem specification is [phase-window-counter.gemspec](phase-window-counter.gemspec).

## Tests

Run the checks from this directory.

```sh
ruby test_counter.rb
```

Minitest and RSpec each exercise the public API against shared behavior cases. Install the pinned developer dependencies into a local directory, then run either framework from this Ruby directory.

```sh
export BUNDLE_GEMFILE="$PWD/../../../sorting/exact-slot-sort/ruby/test_support/Gemfile"
export BUNDLE_PATH="${TMPDIR:-/tmp}/algorithm-ruby-test-gems"
bundle install
bundle exec ruby test/test_phase_window_counter.rb
bundle exec rspec spec
bundle exec ruby ../../../sorting/exact-slot-sort/ruby/test_support/measure.rb minitest
```

The coverage command reports line and branch counts for this implementation. Pass `rspec` to measure that framework. [Coverage results and test scope](../../../sorting/exact-slot-sort/ruby/test_support/README.md)

## Version and registry

This port is available for source use and local packaging. Its public workload results did not qualify for a language release. Across eight public event queries, 0 met the paired rule in discovery and 0 in confirmation. No query passed both panels. [Evidence and raw measurements](../../phase-window-counter/python/benchmarks/public-workloads/)

## Benchmarks

`PhaseWindowCounter.count(keys, w, c)` takes presorted unsigned 64-bit integer keys, a positive uint64 width, and a positive capacity, returning the exact number of phases. The function reads its input without mutation. Ruby Integer supplies exact endpoint arithmetic. The first scan intersects the nonwrapping allowed intervals. The second stores clipped forbidden intervals from wrapping windows, then sorts and merges them.

From the repository root, with Ruby 4.0 and the csv gem.

```sh
ruby intervals/phase-window-counter/ruby/test_counter.rb
python3 intervals/phase-window-counter/python/benchmarks/fixtures/generate.py
python3 sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py ruby intervals/phase-window-counter/ruby/benchmark.rb
```

The recorded run used arm64 CRuby 4.0.6 with YJIT disabled and CSV 3.3.5. The tests compare four methods to direct floor-division binning on 22,876 cases, plus seven large-width cases with known answers and three rejected parameter cases. The benchmark checks fixture hashes, lengths, sortedness and per-method agreement with an independent full event sweep. It measures the counting call on a frozen Array, including algorithm scratch storage, after preparation. Input loading and comparing the returned integer are outside the timing window. Each family-size cell has one discarded warm-up and four measured repetitions. Both block and method order are randomized.

The comparison methods include a sorted signed-endpoint event sweep, a dense phase difference array, a bitset implemented with Ruby Integers, and direct per-phase binning. The bitset uses binary string digit count for the final population count. The dense array runs when width ≤262,144, the bitset when width ≤262,144 and width × max(1,n−c) ≤2³¹, and direct binning when width ≤16,384 and width × max(1,n) ≤4,000,000. The event sweep and candidate always run. These cutoffs keep dense allocations and enumeration bounded for billion- and trillion-scale widths.

### Recorded result

The candidate had the lowest median of the eligible methods in 10 of 24 family-size cells and beat the full event sweep in 18 of 24. At 32,768 keys with a shared admissible interval, its median was 4.04 ms versus 10.97 ms for the best baseline, the dense difference array. In the dense-exclusion family, the difference array was faster. Cell counts compare four-trial medians and include narrow differences.
