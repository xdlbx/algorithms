# Rank Raster Profile in Ruby

[![CC0 1.0 Universal for original work](../../../sorting/exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../../sorting/exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../../sorting/exact-slot-sort/python/paper/badges/native-platforms.svg)](../../../sorting/exact-slot-sort/python/release/platforms/matrix.md#rank-raster-profile)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** With packed Ruby strings of 32,768 NYC yellow-taxi pickups and 60-second bins, the YJIT extension beat the fastest independent control on 25 of 32 date/worker comparisons. The eight-stream scalar-prefix histogram was the strongest alternative on every date. Rank Raster saved 1.9–6.2% across the four paired medians, below the 10% requirement in all four.
>
> [Eight-stream histogram code](benchmarks/packed-60/challenge.cpp#L215) · [Timings](benchmarks/packed-60/decisions.csv) · [Fastest control per date](benchmarks/packed-60/pairs.csv)
<!-- /performance-verdict -->

For a burst report, each returned pair gives a busiest-bin count and the number of clock offsets that produced it in the observed data. [What problem does this solve?](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

[Algorithm guide](../README.md) · [Paper](../Rank-Raster-Profile.pdf)

## Overview and API

For each integer origin p from zero through width−1, assign timestamp x to bin floor((x−p)/width). Return ascending (peak occupancy, number of origins) entries. Their counts sum to width. Input timestamps must be sorted unsigned 64-bit integers. Duplicate timestamps are separate events. The width must be a positive unsigned 64-bit integer. An empty input yields a peak of zero at every origin.

## Source usage

Run from this language directory.

```ruby
require_relative 'lib/rank_raster_profile'
raise unless RankRasterProfile.profile([0, 0, 1, 3], 3) == [[2, 1], [3, 2]]
```

### Packed native input

Build the portable companion with CMake from the algorithm directory. The native library uses the host compiler and CPU. On macOS its suffix is .dylib, on Windows it is .dll. The Python loader uses ctypes. The Ruby loader uses Fiddle. Keep the timestamp buffer immutable during a query.

```sh
cmake -S cpp/native -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build -C Release
```

```ruby
require 'rank_raster_profile'
solver = RankRasterProfile::Native.new('/absolute/path/to/librank_raster_profile_v1.so')
p solver.profile([0,0,1,3].pack('Q*'), 3)
```

### Packed-input research extension

A local prerelease compiles a CRuby extension for callers that already hold packed native-endian timestamps. The measured YJIT extension saved 16.9–21.2% against the same kernel through Fiddle. Its lead over the fastest independent counter was 1.9–6.2%, so the port remains research-only. The package guide includes both raw-source and fresh local-install examples. [Local research package](benchmarks/packed-60/package/) · [Complete comparison](benchmarks/packed-60/)

### Install from GitHub

Add this dependency to your application’s `Gemfile`. Bundler selects `rank-raster-profile` from the nested gemspecs at the pinned revision.

```ruby
source "https://rubygems.org"
gem "rank-raster-profile", git: "https://github.com/xdlbx/algorithms.git",
  ref: "7d0fbc028d0c8607f3c45bdff8980532f45ac1fb", glob: "*/*/ruby/*.gemspec"
```

Run Bundler and call the gem from your application directory. Commit its `Gemfile.lock` to keep the resolved revision.

```sh
bundle install
bundle exec ruby -rrank_raster_profile -e 'raise unless RankRasterProfile.profile([0, 1], 3) == [[1, 1], [2, 2]]'
```

## Local package usage

```sh
gem build rank-raster-profile.gemspec
gem install --local rank-raster-profile-0.1.0.gem
ruby -rrank_raster_profile -e 'p RankRasterProfile.profile([0,0,1,3],3)'
```

## Tests

```sh
ruby test/test_rank_raster_profile.rb
rspec spec
```

The packed-input study adds a 37-method Minitest differential suite, an independent C++ oracle, RSpec cases for native error handling, and evidence-integrity tests. [Commands and coverage](benchmarks/packed-60/#correctness-and-reproduction)

## Version and registry

Source package version 0.1.0. [Language-specific release status and installation](../README.md#version-and-installation). A full Git commit can pin a research revision.
