# Python unit tests and coverage

Both unittest and pytest discovered and passed the same 22 tests across the seven Python implementations. The parameterized differential checks inside those tests cover thousands of input sequences. Coverage instrumentation ran with CPython 3.12.13 and coverage.py 7.17.5. Each published implementation module, optional Mean-Width ctypes wrapper and source compatibility shim is represented in the measured file list. [Per-file counts and versions](coverage.csv)

The script runs each independently packaged leaf in its own process so similarly named compatibility modules are loaded from the intended source tree. It checks that both frameworks discover the same number of tests, that no native integration test was skipped, and that every expected file appears in the coverage report. Each language guide documents its test cases and coverage. Mean-Width tests compile the real ABI-1 C++ library or load `PUBLIC_MWPS` if supplied. The protocol tests use explicit test doubles for ABI failures and impossible-on-this-host storage sizes.

In a fresh Python 3.12 environment, run the following from this directory. A C++20 compiler is required for the default native integration run. The output directory receives individual runner logs, branch data, JSON reports and the merged CSV.

```sh
python3 -m pip install 'pytest==9.2.0' 'coverage==7.17.5'
python3 measure.py /absolute/path/to/research-checkout /tmp/algorithm-python-coverage
cmp coverage.csv /tmp/algorithm-python-coverage/coverage.csv
```
