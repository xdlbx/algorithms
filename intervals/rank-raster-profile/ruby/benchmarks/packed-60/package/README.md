# Packed Rank Raster Profile for CRuby

## Overview and API

`rank-raster-packed-research` is a local source gem for the packed-input experiment. It compiles the study’s CRuby extension and native kernel into one loadable object. Both the extension and the optional Fiddle adapter open that object using its installed path. The package also includes the public Ruby sparse fallback. This prerelease is available for local installation. A supplementary YJIT timing study measures its installed entry points on the primary study’s same 16 dates. [Installed-package protocol and results](https://github.com/xdlbx/algorithms/tree/main/intervals/rank-raster-profile/ruby/benchmarks/packed-60/package/replay)

Supply ascending unsigned 64-bit event ticks as an Array of Integers or as a native-endian binary String produced by `pack('Q*')`. Pass a positive unsigned 64-bit width. The result is an Array of `[peak_occupancy, number_of_grid_origins]` pairs sorted by peak. Repeated ticks count separately. The extension borrows the String and packs Arrays on each call. Freeze a packed String before sharing it across threads. Sorted order and in-range array elements are caller preconditions.

## Local package usage

Building and installing require RubyGems, CRuby 3.0 or newer with development headers, a C compiler, a C++17 compiler, Make and a POSIX dynamic loader. Using an installed package requires the same CRuby ABI it was built for. To build the source gem from the research checkout, run from `intervals/rank-raster-profile/ruby/benchmarks/packed-60`.

```sh
assets=$(mktemp -d)
ruby package/build.rb "$assets"
```

Copy the resulting `.gem` to the consumer machine. Install it directly by path. The gem contains the native and Ruby sources required for this step. RubyGems builds the extension for the active interpreter.

```sh
gem install --local --no-document "$assets/rank-raster-packed-research-0.1.0.pre.1.gem"
ruby -rrank_raster_packed_research -e 'p RankRasterPackedResearch.profile([0, 1, 4, 4].pack("Q*").freeze, 4)'
```

The result is `[[2, 3], [3, 1]]`. The following calls use the same kernel. `EXTENSION` gives direct access to the measured native method. The Fiddle adapter additionally requires the Ruby `fiddle` library. On a CRuby 4 installation that omits it, install a local Fiddle gem compatible with the interpreter (for example, `gem install --local --no-document /path/to/fiddle-1.1.8.gem`, with its libffi build prerequisites). Loading the main package and using the primary extension do not require Fiddle.

```ruby
require 'rank_raster_packed_research'

ticks = [0, 1, 4, 4]
packed = ticks.pack('Q*').freeze
RankRasterPackedResearch.profile(ticks, 4)
RankRasterPackedResearch::EXTENSION.profile(packed, 4)
RankRasterPackedResearch.fiddle.profile(packed, 4)
```

## Source usage

To use the extension directly from the research checkout, run these commands from the same `packed-60` directory. They build into a temporary directory. The extension suffix comes from the selected interpreter, including `.bundle` on macOS and `.so` on Linux.

```sh
leaf=$(cd ../../.. && pwd)
build=$(mktemp -d)
cp package/extconf.rb ext/packed_rank_ext.c challenge.cpp "$leaf/cpp/native/rank_raster.cpp" "$leaf/cpp/native/rank_raster.h" "$build/"
(cd "$build" && ruby extconf.rb && make)
ruby --disable-gems -rrbconfig - "$leaf" "$build" <<'RUBY'
leaf, build = ARGV
require File.join(leaf, 'ruby/lib/rank_raster_profile')
native = File.join(build, "packed_rank_ext.#{RbConfig::CONFIG.fetch('DLEXT')}")
require native
api = PackedRankExtension::Library.new(native)
p api.profile([0, 1, 4, 4].pack('Q*').freeze, 4)
RUBY
```

## Tests

The consumer check imports the package by its installed require name. It compares dense and sparse inputs, duplicates, unsigned extrema, empty inputs, and native-endian Strings with direct counting in physical bins. It also checks invalid widths and truncated words. Run from a directory outside the research checkout with RubyGems enabled.

```sh
check=$(ruby -rrank_raster_packed_research -e 'puts File.join(Gem.loaded_specs.fetch("rank-raster-packed-research").full_gem_path, "test", "consumer.rb")')
ruby "$check"
ruby "$check" --fiddle
```

## Version and availability

Version `0.1.0.pre.1` is an experimental source gem for local installation. The separate canonical `rank-raster-profile` gem has its own API and version. The study’s performance evidence applies to its recorded builds, input representation, workloads and host.
