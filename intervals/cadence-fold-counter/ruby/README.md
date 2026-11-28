# Cadence Fold Counter in Ruby

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#cadence-fold-counter)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On eight held-out PhysioNet ECG records (2,048 beat timestamps each, width 640 ticks, capacity six), CRuby Cadence Fold took 7.41× the fastest alternative’s time at the paired median in worker A. The span check was fastest on seven of the eight records.
>
> [Span-check code](benchmarks/recorded-holdout/cadence_controls.rb#L108) · [Timings](../python/benchmarks/recorded-holdout/summary.csv)
<!-- /performance-verdict -->

For a periodic event log, this counter measures how many reporting-grid offsets keep every bin within a chosen capacity. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

[Algorithm guide](../README.md) · [Research paper](../Cadence-Fold-Counter.pdf)

## Overview and API

`CadenceFoldCounter.count(keys, w, c)` returns how many integer origins p from 0 through w−1 give at most c events in each half-open bin [p+kw, p+(k+1)w). Supply an array of nondecreasing unsigned 64-bit integer coordinates, a positive unsigned 64-bit integer width, and a positive integer capacity. The method preserves its input and counts tied observations separately. At most c observations admit all w origins. Capacity-spaced equal coordinates exclude every origin.

The algorithm processes every c-th event in each lane and records its maximum excursion depth. Widths through 4,096 use an integer mask. Larger widths use sparse interval union. Run the examples from this directory with Ruby 2.7 or newer.

## Source usage

Start `irb -Ilib` from this directory.

```ruby
require 'cadence_fold_counter'

raise unless CadenceFoldCounter.count([5, 9], 7, 1) == 4
raise unless CadenceFoldCounter.count([2**64 - 1] * 2, 7, 1).zero?
```

### Install from GitHub

Add this dependency to your application’s `Gemfile`. Bundler selects `cadence-fold-counter` from the nested gemspecs at the pinned revision.

```ruby
source "https://rubygems.org"
gem "cadence-fold-counter", git: "https://github.com/xdlbx/algorithms.git",
  ref: "7d0fbc028d0c8607f3c45bdff8980532f45ac1fb", glob: "*/*/ruby/*.gemspec"
```

Run Bundler and call the gem from your application directory. Commit its `Gemfile.lock` to keep the resolved revision.

```sh
bundle install
bundle exec ruby -rcadence_fold_counter -e 'raise unless CadenceFoldCounter.count([0, 1], 3, 1) == 1'
```

## Local package usage

Build and consume the local gem in a disposable gem home. The gem contains the Ruby module and its guide.

```sh
export GEM_HOME=$(mktemp -d)
export GEM_PATH="$GEM_HOME"
gem build cadence-fold-counter.gemspec --output "$GEM_HOME/cadence-fold-counter-0.1.0.gem"
gem install --local "$GEM_HOME/cadence-fold-counter-0.1.0.gem" --no-document
(cd /tmp && ruby -rcadence_fold_counter -e 'raise unless CadenceFoldCounter.count([5, 9], 7, 1) == 4')
```

[Ruby gem specification](cadence-fold-counter.gemspec)

## Tests

Use the shared developer dependency set with Bundler and run either public API framework. The API checks use physical-bin occupancy and cover million-event arrays. The benchmark-control differential suite has no framework dependency.

```sh
export BUNDLE_GEMFILE="$PWD/../../../sorting/exact-slot-sort/ruby/test_support/Gemfile"
export BUNDLE_PATH="${TMPDIR:-/tmp}/algorithm-ruby-test-gems"
bundle install
bundle exec ruby test/test_cadence_fold_counter.rb
bundle exec rspec spec
ruby benchmarks/recorded-holdout/test_controls.rb
```

## Version and registry

Version 0.1.0 is a source and local-package research version. The two-worker plain CRuby study qualified 0 of 12 recorded source/width/capacity settings. A public registry release has not been made. [Scope and decisions](../python/benchmarks/recorded-holdout/README.md)

## Benchmarks

Plain CRuby supplies the primary two-worker results, while YJIT, ZJIT and JRuby each ran a smaller preselected panel. The [Ruby benchmark guide](benchmarks/recorded-holdout/README.md) links the raw rows, shared method schedule and comparison rules.
