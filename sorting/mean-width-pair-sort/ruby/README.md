# Mean-Width Pair Sort in Ruby

[![CC0 1.0 Universal for original work](../../exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../exact-slot-sort/python/paper/badges/native-platforms.svg)](../../exact-slot-sort/python/release/platforms/matrix.md#mean-width-pair-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only. This implementation was slower on the public benchmark.** For one million uniform CMU PBBS integer keys on an Apple M1 Pro, Mean-Width Pair Sort took **116.28 ms**. The fastest method tested was Ruby Array#sort! at **110.71 ms**. The compiled binding took 118.19 ms on the same input. [Tested implementation](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/src/ruby_port.rb) · [Ruby Array#sort!](https://docs.ruby-lang.org/en/master/Array.html#method-i-sort-21) · [Measured times](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

When a meter reports once a minute at varying seconds, `MeanWidthPairSort.sort!(keys)` can reconstruct the timestamp order from the batch. The times `[180, 61, 297, 58, 165]` use five fitted 48-second buckets and sort to `[58, 61, 165, 180, 297]`. [How meter times fit into five buckets](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

[Algorithm guide](../README.md) · [Research paper](../Mean-Width-Pair-Sort.pdf)

## Overview and API

Pass a mutable Array of Integer keys in the inclusive range 0 through 2⁶⁴−1. The method sorts that array in place and returns the selected route. Signed 64-bit integer keys can be encoded by adding 2⁶³ to each mathematical value. Subtract 2⁶³ after sorting to recover the signed keys. The scalar API returns only sorted keys. Keep record identities with a separate, explicitly defined tie policy if you need to recover payload order. 

Run these commands from this language directory with Ruby 2.7 or newer.

## Source usage

Start `irb -Ilib` and run the example. The source file is also loadable with `require_relative 'lib/mean_width_pair_sort'` from a script in this directory.

```ruby
require 'mean_width_pair_sort'
keys = [(1 << 64) - 1, 8, 0, 8]
route = MeanWidthPairSort.sort!(keys)
raise unless keys == [0, 8, 8, (1 << 64) - 1]
```

### Install from GitHub

Add this dependency to your application’s `Gemfile`. Bundler selects `mean-width-pair-sort` from the nested gemspecs at the pinned revision.

```ruby
source "https://rubygems.org"
gem "mean-width-pair-sort", git: "https://github.com/xdlbx/algorithms.git",
  ref: "7d0fbc028d0c8607f3c45bdff8980532f45ac1fb", glob: "*/*/ruby/*.gemspec"
```

Run Bundler and call the gem from your application directory. Commit its `Gemfile.lock` to keep the resolved revision.

```sh
bundle install
bundle exec ruby -rmean_width_pair_sort -e 'keys = [7, 1, 7, 0]; MeanWidthPairSort.sort!(keys); raise unless keys == [0, 1, 7, 7]'
```

## Local package usage

Build the gem from this checkout and install it into a temporary gem home. Start `irb` in the same shell and use the example above.

```sh
export GEM_HOME=$(mktemp -d)
export GEM_PATH="$GEM_HOME"
gem build mean-width-pair-sort.gemspec --output "$GEM_HOME/mean-width-pair-sort-0.1.1.gem"
gem install --local "$GEM_HOME/mean-width-pair-sort-0.1.1.gem" --no-document
```

The local gem specification is [mean-width-pair-sort.gemspec](mean-width-pair-sort.gemspec).

## Tests

Run the checks from this directory.

```sh
ruby test_sorter.rb
```

Minitest and RSpec each exercise the public API against shared behavior cases. Install the pinned developer dependencies into a local directory, then run either framework from this Ruby directory.

```sh
export BUNDLE_GEMFILE="$PWD/../../../sorting/exact-slot-sort/ruby/test_support/Gemfile"
export BUNDLE_PATH="${TMPDIR:-/tmp}/algorithm-ruby-test-gems"
bundle install
bundle exec ruby test/test_mean_width_pair_sort.rb
bundle exec rspec spec
bundle exec ruby ../../../sorting/exact-slot-sort/ruby/test_support/measure.rb minitest
```

The coverage command reports line and branch counts for this implementation. Pass `rspec` to measure that framework. [Coverage results and test scope](../../../sorting/exact-slot-sort/ruby/test_support/README.md)

Five ABI protocol cases run in each framework using an explicit dependency double: a mismatched version, allocation and buffer errors, and two unexpected status values. They verify that error returns leave the caller's array intact even after the private storage changes. For the two real ABI integration cases, build the library using the instructions below, set `MWPS_NATIVE_LIB` to the shared library's absolute path, and rerun either framework. The adapter loads that exact source build. With both groups enabled, Minitest and RSpec each recorded 27/27 lines and 18/18 branches in the public Ruby wrapper.

```sh
export MWPS_NATIVE_LIB="$PWD/build/mwps-install/lib/libmean_width_pair_sort_v1.dylib"
bundle exec ruby test/test_mean_width_pair_sort.rb
bundle exec rspec spec
```

Use the platform's shared-library filename on Linux or Windows.


## Version and registry

This implementation is available from this repository for source use and local packaging. Across 4 PBBS comparisons including the native wrapper, the best median fastest-control/candidate time ratio was 0.952x. The public benchmark missed the 10% saving. [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Optional compiled Mean-Width sort

The 0.1.1 package also includes an explicit loader for the version-1 native library. From this language directory, build with CMake and a C++20 compiler. The default API above continues to use the pure-language implementation.

~~~sh
cmake -S ../cpp/native -B build/mwps-native -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$PWD/build/mwps-install"
cmake --build build/mwps-native --config Release && cmake --install build/mwps-native --config Release
~~~

The following example uses the macOS filename and an ordinary mutable Array. The loader uses Fiddle. On Ruby installations that distribute Fiddle separately, install the fiddle gem in the same environment. Each call checks the Integer range, sorts private storage and replaces the contents of the supplied Array.

~~~ruby
require 'mean_width_pair_sort/native'

sorter = MeanWidthPairSort::Native.load('build/mwps-install/lib/libmean_width_pair_sort_v1.dylib')
keys = [(1 << 64) - 1, 8, 0, 8]
route = sorter.sort!(keys)
raise unless keys == [0, 8, 8, (1 << 64) - 1]
~~~

Use the [.so or .dll path and pinned-checkout instructions](../cpp/native/README.md) for other platforms or a reader installing from a standalone language package. The [shared-library source](https://github.com/xdlbx/algorithms/tree/main/sorting/mean-width-pair-sort/cpp/native) lives in the repository. Pass a trusted, locally built library of the same process architecture. Time measurements of the earlier instrumented bindings are available in the [FFI diagnostic](../python/benchmarks/native-binding/).

## Benchmarks

The [shared Ruby sorting benchmark](../../exact-slot-sort/ruby/benchmarks/README.md) describes the workload, controls, timing protocol and results.
