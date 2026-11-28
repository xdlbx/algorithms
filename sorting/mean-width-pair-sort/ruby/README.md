# Mean-Width Pair Sort in Ruby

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

## Local package usage

Build the gem from this checkout and install it into a temporary gem home. Start `irb` in the same shell and use the example above.

```sh
export GEM_HOME=$(mktemp -d)
export GEM_PATH="$GEM_HOME"
gem build mean-width-pair-sort.gemspec --output "$GEM_HOME/mean-width-pair-sort-0.1.0.gem"
gem install --local "$GEM_HOME/mean-width-pair-sort-0.1.0.gem" --no-document
```

The local gem specification is [mean-width-pair-sort.gemspec](mean-width-pair-sort.gemspec).

## Tests

Run the checks from this directory.

```sh
ruby test_sorter.rb
```

## Version and registry

Version 0.1.0 is available from this checkout. If a release is published to RubyGems, this section will identify its verified gem name and version. The local-package instructions above are available now.

## Optional compiled Mean-Width sort

The 0.1.0 package also includes an explicit loader for the version-1 native library. From this language directory, build with CMake and a C++20 compiler. The default API above continues to use the pure-language implementation.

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
