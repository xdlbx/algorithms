# Anchor Mask Counter in Ruby

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#anchor-mask-counter)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On the first held-out month of the UCI household-meter study (256 readings, 61-second bins, capacity one), Anchor Mask took 40.143 µs per query. The fastest tested alternative on that month, the bitset counter, took 38.825 µs. None of the eight public query settings qualified in Ruby.
>
> [Bitset counter code](../../phase-window-counter/ruby/baselines.rb#L47) · [Timings](../../phase-window-counter/python/benchmarks/public-workloads/results/paired.csv) · [All eight settings](../../phase-window-counter/python/benchmarks/public-workloads/results/summary.csv)
<!-- /performance-verdict -->

For a batch processor with bursty arrivals, this function counts clock offsets that keep every fixed-width batch within capacity. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

[Algorithm guide](../README.md) · [Research paper](../Anchor-Mask-Counter.pdf)

## Overview and API

Supply keys in ascending unsigned order. The function reads the input and returns the number of valid integer phases. Width must be positive and fit in an unsigned 64-bit word. Capacity must be a positive integer. A spacing-preserving integer translation can represent signed positions when translated endpoints fit in uint64.

Run these commands from this language directory with Ruby 2.7 or newer.

For widths up to 64, a single word represents all phases. For larger widths, the first positive gap of at most 64 between coordinates separated by the capacity anchors the mask. Constraints intersect the live bits after circular rotation. While seeking the first short gap, the same pass intersects all broad nonwrapping intervals and returns zero as soon as they disagree. If the scan finds no witness and saw no wrapping constraint, it returns the surviving window length immediately. Otherwise it merges the clipped wrapping exclusions in a second pass. Equal coordinates c positions apart imply that the count is zero.

## Source usage

Start `irb -Ilib` and run the example. The source file is also loadable with `require_relative 'lib/anchor_mask_counter'` from a script in this directory.

```ruby
require 'anchor_mask_counter'
raise unless AnchorMaskCounter.count([0, 1], 4, 1) == 1
```

### Install from GitHub

Add this dependency to your application’s `Gemfile`. Bundler selects `anchor-mask-counter` from the nested gemspecs at the pinned revision.

```ruby
source "https://rubygems.org"
gem "anchor-mask-counter", git: "https://github.com/xdlbx/algorithms.git",
  ref: "7d0fbc028d0c8607f3c45bdff8980532f45ac1fb", glob: "*/*/ruby/*.gemspec"
```

Run Bundler and call the gem from your application directory. Commit its `Gemfile.lock` to keep the resolved revision.

```sh
bundle install
bundle exec ruby -ranchor_mask_counter -e 'raise unless AnchorMaskCounter.count([0, 1], 3, 1) == 1'
```

## Local package usage

Build the gem from this checkout and install it into a temporary gem home. Start `irb` in the same shell and use the example above.

```sh
export GEM_HOME=$(mktemp -d)
export GEM_PATH="$GEM_HOME"
gem build anchor-mask-counter.gemspec --output "$GEM_HOME/anchor-mask-counter-0.1.0.gem"
gem install --local "$GEM_HOME/anchor-mask-counter-0.1.0.gem" --no-document
```

The local gem specification is [anchor-mask-counter.gemspec](anchor-mask-counter.gemspec).

## Tests

Run the checks from this directory.

```sh
ruby test_counter.rb
```

The differential suite performs 12,760 comparisons with an independent bin-occupancy oracle. It includes duplicate keys, positive witness gaps of 1, 63, 64 and 65, unsigned extremes, and invalid parameters.

Minitest and RSpec each exercise the public API against shared behavior cases. Install the pinned developer dependencies into a local directory, then run either framework from this Ruby directory.

```sh
export BUNDLE_GEMFILE="$PWD/../../../sorting/exact-slot-sort/ruby/test_support/Gemfile"
export BUNDLE_PATH="${TMPDIR:-/tmp}/algorithm-ruby-test-gems"
bundle install
bundle exec ruby test/test_anchor_mask_counter.rb
bundle exec rspec spec
bundle exec ruby ../../../sorting/exact-slot-sort/ruby/test_support/measure.rb minitest
```

The coverage command reports line and branch counts for this implementation. Pass `rspec` to measure that framework. [Coverage results and test scope](../../../sorting/exact-slot-sort/ruby/test_support/README.md)

## Version and registry

This port is available for source use and local packaging. Its public workload results did not qualify for a language release. Across eight public event queries, 0 met the paired rule in discovery and 0 in confirmation. No query passed both panels. [Evidence and raw measurements](../../phase-window-counter/python/benchmarks/public-workloads/)

## Benchmarks

See the [shared benchmark and reproduction guide](../python/benchmarks/README.md) for the timed controls, input families and validation protocol.
