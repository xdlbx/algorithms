# Ruby behavior tests and coverage

Each Ruby project has a conventional `test/test_*.rb` Minitest entry point and a `spec/*_spec.rb` RSpec entry point. Both frameworks exercise the same named cases through the public API. Sorting tests compare the returned ordering with Ruby's unsigned-range Integer ordering, check the caller's Array, and verify explicit fast-path and fallback routes. Interval tests compare results with an independent event-segment occupancy calculation, check unsigned endpoints and mask-width boundaries, and exercise invalid parameters. [Shared contract cases](contracts.rb) · [Per-framework results and source fingerprints](coverage.csv)

On Ruby 4.0.6, Minitest 6.1.0 passed 35 tests with 6,918 assertions. RSpec 3.13.2 passed 35 examples. Both framework runs included the explicitly loaded ABI 1 wrapper for Mean-Width Pair Sort. The seven pure Ruby implementations together reached 244/244 instrumented lines and 135/135 Ruby branch alternatives in each run.

| Ruby implementation | Lines covered | Branches covered |
| --- | ---: | ---: |
| Exact Slot Sort | 19/19 | 6/6 |
| One Spill Sort | 33/33 | 14/14 |
| Twin Bucket Sort | 32/32 | 14/14 |
| Any Spacing Pair Sort | 32/32 | 14/14 |
| Mean-Width Pair Sort | 31/31 | 14/14 |
| Phase Window Counter | 37/37 | 28/28 |
| Anchor Mask Counter | 60/60 | 45/45 |
| Optional Mean-Width Ruby wrapper | 27/27 | 18/18 |

The integration cases call the locally compiled ABI 1 library. They check all four ordinary route codes, unsigned extrema, and preservation of the caller's array when arguments are rejected. Five separate [ABI protocol cases](native_protocol.rb) use a Ruby test double for an incompatible reported ABI version, native allocation failure (−2), rejected buffer (−1), and unexpected positive and negative status codes (4 and −3). The test double deliberately modifies private packed storage before returning each error. Both frameworks verified the documented exception type and the caller's original array contents. Each framework recorded 27/27 executable lines and 18/18 branch alternatives in the Ruby wrapper across both groups. The coverage scope includes Ruby source. C++ and Fiddle have separate implementations and instrumentation.

## Reproduce

The seven Ruby language guides have per-project commands under **Tests**. From this shared directory, install the locked testing dependencies and run every framework in its own process:

```sh
export BUNDLE_GEMFILE="$PWD/Gemfile"
export BUNDLE_PATH="${TMPDIR:-/tmp}/algorithm-ruby-test-gems"
bundle install
bundle exec ruby record_coverage.rb /tmp/ruby-coverage.csv
```

To include the optional wrapper, build the shared library and set `MWPS_NATIVE_LIB` before running the command. In this example the path is for macOS; use the generated `.so` or `.dll` on other platforms.

```sh
cmake -S ../../../mean-width-pair-sort/cpp/native -B /tmp/mean-sort-abi -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/mean-sort-abi --config Release
export MWPS_NATIVE_LIB=/tmp/mean-sort-abi/libmean_width_pair_sort_v1.dylib
bundle exec ruby record_coverage.rb /tmp/ruby-coverage.csv
```

The development bundle pins Minitest, RSpec, Fiddle and their resolved dependencies. Each release gem keeps its existing runtime package requirements. `measure.rb` uses Ruby's built-in Coverage module and filters its results to the selected algorithm's public source file and, when requested, the opt-in wrapper. The CSV identifies missed Ruby branch source spans and hashes every measured file. Coordinate classes, hash-seeded small experiments, million-key correctness checks and qualification benchmarks have their own broader datasets. [Both counters' cross-language correctness corpus](../../../../intervals/phase-window-counter/python/benchmarks/correctness-corpus/README.md)
