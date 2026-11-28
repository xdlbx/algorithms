# Peak Pair Profile in Ruby

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#peak-pair-profile)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** Ruby ZJIT passed the pure-Ruby comparison on 20,000 Google cluster submissions per block at five-second width. In the follow-up, compiled aligned-bin and threshold-window counters called from Ruby beat it on all 32 block/worker comparisons, including conversion. Ruby Peak Pair took 6.44–8.69× the fastest control’s time across the four paired medians.
>
> [Compiled controls and Ruby boundary](benchmarks/native-challenge/bridge.cpp) · [Timings](benchmarks/native-challenge/worker-1.csv) · [All four medians](benchmarks/native-challenge/README.md)
<!-- /performance-verdict -->

For a reporting dashboard, each returned pair gives a busiest-bin count and the number of clock offsets that produced it in the observed data. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

[Algorithm guide](../README.md) · [Paper](../Peak-Pair-Profile.pdf)

## Overview and API

For each integer origin p from zero through width−1, assign timestamp x to bin floor((x−p)/width). Return ascending (peak occupancy, number of origins) entries. Their counts sum to width. Input timestamps must be sorted unsigned 64-bit integers. Duplicate timestamps are separate events. The width must be a positive unsigned 64-bit integer. An empty input yields a peak of zero at every origin.

## Source usage

Run from this language directory.

```ruby
require_relative 'lib/peak_pair_profile'
raise unless PeakPairProfile.profile([0, 0, 1, 3], 3) == [[2, 1], [3, 2]]
```

### Install from GitHub

Add this dependency to your application’s `Gemfile`. Bundler selects `peak-pair-profile` from the nested gemspecs at the pinned revision.

```ruby
source "https://rubygems.org"
gem "peak-pair-profile", git: "https://github.com/xdlbx/algorithms.git",
  ref: "7d0fbc028d0c8607f3c45bdff8980532f45ac1fb", glob: "*/*/ruby/*.gemspec"
```

Run Bundler and call the gem from your application directory. Commit its `Gemfile.lock` to keep the resolved revision.

```sh
bundle install
bundle exec ruby -rpeak_pair_profile -e 'raise unless PeakPairProfile.profile([0, 1], 3) == [[1, 1], [2, 2]]'
```

## Local package usage

```sh
gem build peak-pair-profile.gemspec
gem install --local peak-pair-profile-0.1.0.gem
ruby -rpeak_pair_profile -e 'p PeakPairProfile.profile([0,0,1,3],3)'
```

## Tests

```sh
ruby test/test_peak_pair_profile.rb
rspec spec
```

## Version and registry

Source package version 0.1.0. [Language-specific release status and installation](../README.md#version-and-installation). A full Git commit can pin a research revision.
