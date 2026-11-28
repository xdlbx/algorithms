# Rank Raster Profile in Ruby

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
