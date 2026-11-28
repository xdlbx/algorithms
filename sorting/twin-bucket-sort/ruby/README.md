# Twin-Bucket Sort in Ruby

[![CC0 1.0 Universal for original work](../../exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../exact-slot-sort/python/paper/badges/native-platforms.svg)](../../exact-slot-sort/python/release/platforms/matrix.md#twin-bucket-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On one million uniform PBBS keys on Apple M1 Pro, Twin-Bucket Sort was slower than Ruby Array#sort! (**117.41&nbsp;ms** versus **110.71&nbsp;ms**). [Tested implementation](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/src/ruby_port.rb) · [Ruby Array#sort!](https://docs.ruby-lang.org/en/master/Array.html#method-i-sort-21) · [Measured times](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

To restore playback order for per-frame audio peaks, `TwinBucketSort.sort!(keys)` can handle several pairs caused by a clip offset. For 8-sample frames starting at 4, `[42, 14, 30, 10, 46, 24]` sorts to `[10, 14, 24, 30, 42, 46]` by ordering three pairs. [How a clip offset produces several pairs](../README.md#what-problem-does-this-solve)

[Source example](#source-usage) · [Install from GitHub](#install-from-github) · [Study](../README.md) · [Paper](../Twin-Bucket-Sort.pdf) · [Free reuse (CC0)](../../../README.md#reuse)

## Overview and API

With Ruby 2.7+, pass a mutable Ruby `Array` of integers from 0 through 2⁶⁴−1. `TwinBucketSort.sort!(keys)` sorts it in place, preserves duplicates and returns the route taken. Run the examples from this directory.

<details>
<summary>Signed keys and record order</summary>

For signed 64-bit order, add 2⁶³ to each key before sorting and subtract it afterward. To retain associated records, carry their identities separately and define how to order ties.

</details>

## Source usage

Start `irb -Ilib` and run the example. The source file is also loadable with `require_relative 'lib/twin_bucket_sort'` from a script in this directory.

```ruby
require 'twin_bucket_sort'
keys = [(1 << 64) - 1, 8, 0, 8]
route = TwinBucketSort.sort!(keys)
raise unless keys == [0, 8, 8, (1 << 64) - 1]
```

### Install from GitHub

Add this dependency to your application’s `Gemfile`. Bundler selects `twin-bucket-sort` from the nested gemspecs at the pinned revision.

```ruby
source "https://rubygems.org"
gem "twin-bucket-sort", git: "https://github.com/xdlbx/algorithms.git",
  ref: "7d0fbc028d0c8607f3c45bdff8980532f45ac1fb", glob: "*/*/ruby/*.gemspec"
```

<details>
<summary>Install and check the pinned gem</summary>

Run Bundler and call the gem from your application directory. Commit its `Gemfile.lock` to keep the resolved revision.

```sh
bundle install
bundle exec ruby -rtwin_bucket_sort -e 'keys = [7, 1, 7, 0]; TwinBucketSort.sort!(keys); raise unless keys == [0, 1, 7, 7]'
```

</details>

## Local package usage

Build the gem from this checkout and install it into a temporary gem home. Start `irb` in the same shell and use the example above.

```sh
export GEM_HOME=$(mktemp -d)
export GEM_PATH="$GEM_HOME"
gem build twin-bucket-sort.gemspec --output "$GEM_HOME/twin-bucket-sort-0.1.0.gem"
gem install --local "$GEM_HOME/twin-bucket-sort-0.1.0.gem" --no-document
```

The local gem specification is [twin-bucket-sort.gemspec](twin-bucket-sort.gemspec).

## Tests

Run the checks from this directory.

```sh
ruby test_sorter.rb
```

<details>
<summary>Minitest, RSpec and coverage</summary>

Minitest and RSpec each exercise the public API against shared behavior cases. Install the pinned developer dependencies into a local directory, then run either framework from this Ruby directory.

```sh
export BUNDLE_GEMFILE="$PWD/../../../sorting/exact-slot-sort/ruby/test_support/Gemfile"
export BUNDLE_PATH="${TMPDIR:-/tmp}/algorithm-ruby-test-gems"
bundle install
bundle exec ruby test/test_twin_bucket_sort.rb
bundle exec rspec spec
bundle exec ruby ../../../sorting/exact-slot-sort/ruby/test_support/measure.rb minitest
```

The coverage command reports line and branch counts for this implementation. Pass `rspec` to measure that framework. [Coverage results and test scope](../../../sorting/exact-slot-sort/ruby/test_support/README.md)

</details>

## Version and registry

Research source and local packages are available. [Qualification by language](../README.md#version-and-installation) · [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Benchmarks

The [shared Ruby sorting benchmark](../../exact-slot-sort/ruby/benchmarks/README.md) describes the workload, controls, timing protocol and results.
