# Exact Slot Sort in Ruby

[Algorithm guide](../README.md) · [Research paper](../Exact-Slot-Sort.pdf)

## Overview and API

Pass a mutable Array of Integer keys in the inclusive range 0 through 2⁶⁴−1. The method sorts that array in place and returns the selected route. Signed 64-bit integer keys can be encoded by adding 2⁶³ to each mathematical value. Subtract 2⁶³ after sorting to recover the signed keys. The scalar API returns only sorted keys. Keep record identities with a separate, explicitly defined tie policy if you need to recover payload order. 

Run these commands from this language directory with Ruby 2.7 or newer.

## Source usage

Start `irb -Ilib` and run the example. The source file is also loadable with `require_relative 'lib/exact_slot_sort'` from a script in this directory.

```ruby
require 'exact_slot_sort'
keys = [(1 << 64) - 1, 8, 0, 8]
route = ExactSlotSort.sort!(keys)
raise unless keys == [0, 8, 8, (1 << 64) - 1]
```

## Local package usage

Build the gem from this checkout and install it into a temporary gem home. Start `irb` in the same shell and use the example above.

```sh
export GEM_HOME=$(mktemp -d)
export GEM_PATH="$GEM_HOME"
gem build exact-slot-sort.gemspec --output "$GEM_HOME/exact-slot-sort-0.1.0.gem"
gem install --local "$GEM_HOME/exact-slot-sort-0.1.0.gem" --no-document
```

The local gem specification is [exact-slot-sort.gemspec](exact-slot-sort.gemspec).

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
bundle exec ruby test/test_exact_slot_sort.rb
bundle exec rspec spec
bundle exec ruby ../../../sorting/exact-slot-sort/ruby/test_support/measure.rb minitest
```

The coverage command reports line and branch counts for this implementation. Pass `rspec` to measure that framework. [Coverage results and test scope](../../../sorting/exact-slot-sort/ruby/test_support/README.md)

The [shared Cucumber acceptance suite](acceptance/README.md) exercises all five sorting APIs, both interval counters and the optional compiled Mean-Width wrapper.

## Version and registry

This implementation is available from this repository for source use and local packaging. Its private language release is withheld under the public-workload rule. Across 2 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.983x. The public benchmark missed the 10% saving. [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Benchmarks

The [shared Ruby sorting benchmark](benchmarks/README.md) describes the workload, controls, timing protocol and results.
