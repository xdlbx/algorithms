# Anchor Mask Counter in Ruby

[Algorithm guide](../README.md) · [Research paper](../Anchor-Mask-Counter.pdf)

## Overview and API

Supply keys in ascending unsigned order. The function reads the input and returns the number of valid integer phases. Width must be positive and fit in an unsigned 64-bit word. Capacity must be a positive integer. A spacing-preserving integer translation can represent signed positions when translated endpoints fit in uint64.

Run these commands from this language directory with Ruby 2.7 or newer.

For widths up to 64, a single word represents all phases. For larger widths, the first positive gap of at most 64 between coordinates separated by the capacity anchors the mask. Constraints intersect the live bits after circular rotation. While seeking the first short gap, the same pass intersects all broad nonwrapping intervals and returns zero as soon as they disagree. If the scan finds no witness and saw no wrapping constraint, it returns the surviving window length immediately. Otherwise it merges the clipped wrapping exclusions in a second pass. Equal coordinates c positions apart imply that the count is zero.

## Source usage

Start `irb -Ilib` and run the example. The source file is also loadable with `require_relative 'lib/anchor_mask_counter'` from a script in this directory.

```ruby
require 'anchor_mask_counter'
raise unless AnchorMaskCounter.count([0, 1], 4, 1) == 1
```

## Local package usage

Build the gem from this checkout and install it into a temporary gem home. Start `irb` in the same shell and use the example above.

```sh
export GEM_HOME=$(mktemp -d)
export GEM_PATH="$GEM_HOME"
gem build anchor-mask-counter.gemspec --output "$GEM_HOME/anchor-mask-counter-0.1.0.gem"
gem install --local "$GEM_HOME/anchor-mask-counter-0.1.0.gem" --no-document
```

The local gem specification is [anchor-mask-counter.gemspec](anchor-mask-counter.gemspec).

## Tests

Run the checks from this directory.

```sh
ruby test_counter.rb
```

The differential suite performs 12,760 comparisons with an independent bin-occupancy oracle. It includes duplicate keys, positive witness gaps of 1, 63, 64 and 65, unsigned extremes, and invalid parameters.

## Version and registry

Version 0.1.0 is available from this checkout. If a release is published to RubyGems, this section will identify its verified gem name and version. The local-package instructions above are available now.


## Benchmarks

See the [shared benchmark and reproduction guide](../python/benchmarks/README.md) for the timed controls, input families and validation protocol.
