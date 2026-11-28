# Reproduce the interval coverage tables

Run the checker from a complete checkout to measure the Python and Ruby implementations of Cadence Fold Counter, Peak Pair Profile and Rank Raster Profile. By default it compares all nine measurements with the three stored tables, prints any difference, and returns a nonzero exit status if a suite fails or counts differ. It uses temporary build and coverage directories. [Replay script](check_interval_coverage.py)

## Set up the test environment

The pinned Python tools require Python 3.11 or newer. The locked Ruby dependency set supports Ruby 3.3 through 4.0. The reference run used CPython 3.12.13, coverage.py 7.17.5, pytest 9.2.0, CRuby 4.0.6, Bundler 4.0.16 and Apple clang 17.0.0 on arm64 macOS. The script selects shared-library flags for macOS and Linux and requires a C++17 compiler. Ruby's locked dependencies include Minitest 6.1.0, RSpec 3.13.2, CSV 3.3.7 and Fiddle 1.1.8. Building Fiddle on Linux may require the Ruby and libffi development headers. After installing the dependencies the replay runs offline. Coverage denominators reflect what each runtime instruments and may change across versions. [Gemfile](../../ruby/test_support/Gemfile) · [Locked versions and platforms](../../ruby/test_support/Gemfile.lock)

From the repository root, use an isolated environment for Python and an external bundle directory for the Ruby development gems. The example assumes Ruby and Bundler are on PATH.

```sh
tools_dir=$(mktemp -d)
python3 -m venv "$tools_dir/python"
"$tools_dir/python/bin/python" -m pip install coverage==7.17.5 pytest==9.2.0

export BUNDLE_GEMFILE="$PWD/sorting/exact-slot-sort/ruby/test_support/Gemfile"
export BUNDLE_PATH="$tools_dir/ruby"
BUNDLE_FROZEN=true bundle install

"$tools_dir/python/bin/python" sorting/exact-slot-sort/python/paper/check_interval_coverage.py
```

The checker uses the invoking Python, `ruby` on PATH (or `RUBY`), `CXX` (or `c++`), and the checkout's Gemfile. It respects the installed bundle and `BUNDLE_PATH`. Pass `--python`, `--ruby` or `--cxx` to select other executables. Use `--output-dir /tmp/interval-results` to keep the three measured CSVs, Python JSON reports and per-framework Ruby source reports. Use `--update` for an intentional refresh after all tests succeed.

## What is counted

- Python runs its unittest behavior cases under pytest and measures statements and branches in the single public implementation module per algorithm. Rank Raster also appends the Python shared-library integration test to the measurement.
- Ruby's standard Coverage API measures executable lines and branch outcomes in the public Ruby source file. Minitest and RSpec run in separate processes using the common behavioral cases.
- The checker builds two Rank Raster libraries from the checked-out C++ source. It runs the public ABI integration probes against the production build. For measured tests, a second real build exposes the optional benchmark dispatcher, allowing Ruby to exercise it on ordinary and packed data. Python's unusual native-word-size rejection is exercised using a test double reporting a 16-byte element size. The recorded coverage figures omit the C++ machine code, test code and timing harnesses.

[Cadence Fold counts](../../../../intervals/cadence-fold-counter/python/paper/test-coverage.csv) · [Peak Pair counts](../../../../intervals/peak-pair-profile/python/paper/test-coverage.csv) · [Rank Raster counts](../../../../intervals/rank-raster-profile/python/paper/test-coverage.csv)
