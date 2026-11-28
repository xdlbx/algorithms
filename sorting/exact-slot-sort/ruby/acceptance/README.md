# Ruby acceptance tests

The Gherkin features exercise the public in-place sorting APIs for five algorithms and the phase-count APIs for both interval algorithms. They cover caller-owned arrays, unsigned ordering, duplicates, collision fallback, wraparound phases, and capacities. The optional native scenario calls the Ruby ABI wrapper for Mean-Width Pair Sort.

## Run the portable suite

From this directory, use Ruby and Bundler. The lockfile records the tested Cucumber version. Dependencies for acceptance testing stay in this test project.

```sh
bundle install
bundle exec cucumber --tags 'not @native'
```

## Run the compiled wrapper

Build the [Mean-Width C++ library](../../../mean-width-pair-sort/cpp/native/README.md). Set `MWPS_LIBRARY` to the resulting shared library. Its extension is typically `.dylib`, `.so`, or `.dll`. Passing the variable enables the full feature list, including the compiled path.

```sh
MWPS_LIBRARY=/absolute/path/to/libmean_width_pair_sort_v1.dylib bundle exec cucumber
```

Ruby 4.0 with Cucumber 12.0.1 passed the 17 portable scenarios (63 steps) and all 18 scenarios (66 steps) with the compiled library. [Cucumber-Ruby installation](https://cucumber.io/docs/installation/ruby/)
