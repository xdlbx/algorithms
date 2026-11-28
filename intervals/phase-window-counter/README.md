# Phase Window Counter

Given sorted unsigned 64-bit keys, a width w ≥ 1 and a cap c ≥ 1, count the offsets p in 0 through w−1 for which every width-w bucket holds at most c keys. This can be used to test whether an existing time grid or spatial partition can be shifted to meet a capacity limit.

[Paper](Phase-Window-Counter.pdf) · [Lean proof](PhaseWindowCounter.lean) · [Release 0.1.0](https://github.com/xdlbx/algorithms/releases/tag/phase-window-counter-v0.1.0) · [Usage](#source-and-package-usage)

## Performance comparisons

<!-- readme-comparison:start -->

[![Phase Window Counter against the fastest measured baseline for each language and input family](python/paper/readme-comparison.png)](python/paper/readme-comparison.png)

Each cell names the eligible baseline with the smallest median elapsed time and shows the median of its paired time ratios to Phase Window Counter. The candidate was faster in 13 cells, slower in 26. One timer-limited cell is shaded gray. Each fixture used the panel of baselines recorded for its size and grid width. The Rust supplement separately measures short calls in warm batches.

[Chart values](python/paper/readme-comparison.csv) · [Chart source](../../sorting/exact-slot-sort/python/paper/build_readme_charts.py) · [Python timings](python/timings.csv) · [Java timings](java/timings.csv) · [Rust timings](rust/timings.csv) · [Ruby timings](ruby/timings.csv) · [Rust short-call batches](rust/short-call-batches.csv)

<!-- readme-comparison:end -->

On 32,768 sorted keys with a common feasible window, the counter beat the fastest eligible baseline in every language. On the dense-exclusion inputs at that size, a difference array was faster in every language. [All 96 language and workload comparisons](python/paper/best-baselines.csv).

## Source and package usage

The language guides include a runnable source example, instructions for building and consuming a local package, and its tests. The distributed package version is **0.1.0**.

| Language | Use the source | Use the package |
| --- | --- | --- |
| Python | [Source example](python/README.md#source-usage) | [Local package](python/README.md#local-package-usage) |
| Java | [Source example](java/README.md#source-usage) | [Local package](java/README.md#local-package-usage) |
| Rust | [Source example](rust/README.md#source-usage) | [Local package](rust/README.md#local-package-usage) |
| Ruby | [Source example](ruby/README.md#source-usage) | [Local package](ruby/README.md#local-package-usage) |

## Version and installation

Version **0.1.0** uses the scoped tag `phase-window-counter-v0.1.0`. With access to this private repository, the [versioned release](https://github.com/xdlbx/algorithms/releases/tag/phase-window-counter-v0.1.0) supplies an offline ZIP with the wheel, gem, JAR, crate, paper, proof and checksums.

To check out exactly this version and install the Java artifact into your local Maven repository:

```sh
git clone --depth 1 --branch phase-window-counter-v0.1.0 git@github.com:xdlbx/algorithms.git algorithms-phase-window-counter-v0.1.0
git -C algorithms-phase-window-counter-v0.1.0 checkout --detach phase-window-counter-v0.1.0
git -C algorithms-phase-window-counter-v0.1.0 rev-parse HEAD
mvn -f algorithms-phase-window-counter-v0.1.0/intervals/phase-window-counter/java/pom.xml install
```

Install the Python package directly from its tagged monorepo subdirectory:

```sh
python -m pip install 'phase-window-counter @ git+ssh://git@github.com/xdlbx/algorithms.git@phase-window-counter-v0.1.0#subdirectory=intervals/phase-window-counter/python'
```

For a Rust consumer, add the tagged Git dependency under `[dependencies]` in Cargo.toml:

```toml
phase-window-counter = { git = "ssh://git@github.com/xdlbx/algorithms.git", tag = "phase-window-counter-v0.1.0", version = "=0.1.0" }
```

If Git can access the private repository over SSH and Cargo reports an SSH-agent authentication error, run `CARGO_NET_GIT_FETCH_WITH_CLI=true cargo build` in the consumer project. Cargo then uses the same Git executable and SSH configuration as the successful clone.

For a Ruby consumer, add the following to its Gemfile, then run `bundle install`:

```ruby
gem 'phase-window-counter', '= 0.1.0', git: 'ssh://git@github.com/xdlbx/algorithms.git',
    tag: 'phase-window-counter-v0.1.0', glob: 'intervals/phase-window-counter/ruby/*.gemspec'
```

See the [Python](python/README.md), [Java](java/README.md), [Ruby](ruby/README.md) and [Rust](rust/README.md) guides for public APIs, local builds and usage examples.

## How it works

For example, with keys [2, 9, 21, 28], width 8 and cap 1, six offsets work. They are 0, 1, 3, 4, 6 and 7. If the input contains at most c keys, every offset works. The public functions take presorted keys; sorting an unsorted input is a separate cost.

Each pair of keys c positions apart must have a grid boundary strictly after the first and at or before the second. Short gaps constrain the grid origin to a circular interval of residues. The algorithm intersects ordinary intervals, clips exclusions from the wrapping intervals to that window, and counts uncovered offsets. For m = max(0, n−c) windows and h clipped exclusions the native algorithm uses O(1 + m + h log(h+1)) word work and O(1+h) auxiliary words in the Python and Ruby implementations. Java and Rust reserve space for H raw wrapping constraints before clipping, giving O(1+H) allocated space in those ports. This is particularly useful for huge widths and few surviving exclusions. Dense arrays or bitsets can win at modest widths.

## Verification and tests

From this directory, run `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true PhaseWindowCounter.lean`. The [standalone proof](PhaseWindowCounter.lean) establishes that the result equals exhaustive occupancy counting on sorted natural keys. See the [axiom audit](python/paper/lean-audit.txt) and the language guides for differential tests.

## Benchmarks and reproduction

The primary corpus covers 24 workload-size combinations, 96 measured fixtures and 1,704 timed method calls. It includes huge widths, dense and sparse exclusions, impossible windows, duplicate coordinates and a real meter clock. The [fixture generator](python/benchmarks/fixtures/generate.py), [paper source and measurement audit](python/paper/), and [Rust short-call batches](rust/short-call-batches.csv) support replay.

### Million-key workloads

Six [million-coordinate correctness cases](python/benchmarks/large-inputs/) gave 24 agreements across Python, Java, Rust and Ruby. With width 18,446,744,073,709,551,615 and capacity equal to the input size, every phase was valid. Performance measurements and analytic scale checks have separate tables.

## Related work

The method combines Klee’s interval-union measure with a discrete grid-occupancy constraint. Earlier work on shifting histogram anchors studies stability and shapes. The [paper](Phase-Window-Counter.pdf) explains this distinction and the scope of the Lean result. [Klee](https://doi.org/10.1080/00029890.1977.11994336) · [Simonoff and Udina](https://econ-papers.upf.edu/papers/133.pdf) · [Weber](https://ww2.amstat.org/meetings/proceedings/2016/data/assets/pdf/389648.pdf).
