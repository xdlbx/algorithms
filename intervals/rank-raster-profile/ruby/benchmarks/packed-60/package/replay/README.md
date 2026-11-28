# Installed-package YJIT replay

This supplementary run calls the locally installed package on the original Ruby study’s eight March and eight September 2019 dates. It repeats the registered schedules with 32,768 sorted uint64 pickups and width 60, using both a frozen native-endian String and an ordinary Array. The same physical dates are measured in workers A and B. [Pre-timing plan](PLAN.md) · [Frozen inputs and procedures](FROZEN.sha256) · [Installed build identity](installation.json)

## Results

The installed package’s C extension beat the fastest independent method on 24 of 32 worker-date comparisons with packed Strings and on 4 of 32 with ordinary Arrays. Its largest worker-month median time reduction on packed inputs was 5.2%. None of the four binding/representation combinations met the prespecified 10% margin in any worker-month.

Each table entry is the median of eight candidate-to-fastest-independent time ratios, followed by the number of strict date wins. A ratio below 1 favors the installed candidate. Both workers use the same 16 physical dates.

| Installed API and input | A March | A September | B March | B September | Wins / 32 |
|---|---:|---:|---:|---:|---:|
| Extension, packed String | 1.022 (3/8) | 0.950 (5/8) | 0.985 (8/8) | 0.948 (8/8) | 24 |
| Fiddle, packed String | 1.239 (0/8) | 1.158 (0/8) | 1.224 (0/8) | 1.148 (0/8) | 0 |
| Extension, Array | 1.014 (0/8) | 1.005 (2/8) | 1.014 (1/8) | 1.010 (1/8) | 4 |
| Fiddle, Array | 1.023 (1/8) | 1.020 (0/8) | 1.021 (0/8) | 1.016 (0/8) | 1 |

All four workers used CRuby 4.0.6 with YJIT, Fiddle 1.1.8 and the same combined native object on an Apple M1 Pro. They produced 7,104 registered batches across the 37 methods and both input representations. Each of the 90,673 timed return values matched the independently computed sparse histogram. All date comparisons used resolved timings. [Raw batches and process receipts](raw/) · [Full paired summaries, including the extension against all other methods](summary.csv) · [Result checksums](RESULTS.sha256)

## Methods

The extension candidate calls `RankRasterPackedResearch.profile`, including its Ruby forwarding method. The Fiddle candidate uses the method on `RankRasterPackedResearch.fiddle`. All 37 method handles are prepared before measurement. Each of the 30 native control entries uses the same installed shared object as both candidates. The other four independent controls use Ruby source, and the pure Ruby rank implementation is retained as a sibling. The worker checks complete newly materialized outputs after each timed call. [Panel adapter](installed_panel.rb) · [Original worker](../../worker.rb) · [Study controls](../../design.py)

The source gem contains the measured C extension, C++ rank kernel, all native control kernels and canonical Ruby fallback. The installation probe compared every source archive member with its installed file. The runner verifies that the checkout’s source fallback is byte-identical to the installed copy before retaining the latter’s loaded methods. Each worker records its PID, runtime and hashes of the gem, fallback and shared object. The clocks for startup and imports include the extra package loading and validation in this setup. [Build instructions](../README.md) · [Installation probe](install_probe.rb)

## Reproduce

Run from this directory with CPython 3, CRuby 4.0.6 and YJIT. Use a fresh scratch directory and a gem home that will hold the research prerelease and Fiddle. The commands use the interpreter’s standard gem directory for the CSV library. Supply an offline Fiddle gem compatible with your installation.

```sh
work=$(mktemp -d)
ruby_bin=$(ruby -rrbconfig -e 'puts File.realpath(RbConfig.ruby)')
standard_gems=$(ruby -rrubygems -e 'puts Gem.default_dir')
export GEM_HOME="$work/gems"
export GEM_PATH="$GEM_HOME:$standard_gems"
ruby ../build.rb "$work/assets"
gem install --local --no-document "$work"/assets/*.gem /path/to/fiddle-1.1.8.gem
python3 ../../prepare.py unpack "$work/fixtures"
python3 run.py seal --ruby "$ruby_bin" --installation "$work/installation.json"
python3 run.py measure --ruby "$ruby_bin" --installation "$work/installation.json" \
  --fixtures "$work/fixtures" --out "$work/raw"
python3 summarize.py "$work/raw" "$work/summary.csv" --installation "$work/installation.json"
```

For concurrent experiments, put the raw output under the same scratch parent as the primary Ruby run so both runners acquire `ruby-packed-60.lock`. Each run needs an empty output directory. A replay on a different build records its own installation receipt.

To check the published results offline, verify the frozen inputs and raw archive, then validate the four observed processes and their schedules and outputs with the original analyzer. This analysis requires only Python’s standard library.

```sh
shasum -a 256 -c FROZEN.sha256
shasum -a 256 -c RESULTS.sha256
python3 summarize.py raw /tmp/packed-ruby-installed-summary.csv
cmp summary.csv /tmp/packed-ruby-installed-summary.csv
```
