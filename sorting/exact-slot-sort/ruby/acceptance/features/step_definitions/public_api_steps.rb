# frozen_string_literal: true
require 'pathname'

catalog = Pathname.new(__dir__).join('../../../../../..').expand_path
%w[exact-slot-sort one-spill-sort twin-bucket-sort any-spacing-pair-sort mean-width-pair-sort].each do |slug|
  require catalog.join('sorting', slug, 'ruby', 'lib', slug.tr('-', '_')).to_s
end
%w[phase-window-counter anchor-mask-counter].each do |slug|
  require catalog.join('intervals', slug, 'ruby', 'lib', slug.tr('-', '_')).to_s
end
sorters = { 'Exact Slot Sort' => ExactSlotSort, 'One Spill Sort' => OneSpillSort,
            'Twin Bucket Sort' => TwinBucketSort, 'Any Spacing Pair Sort' => AnySpacingPairSort,
            'Mean-Width Pair Sort' => MeanWidthPairSort }
counters = { 'Phase Window Counter' => PhaseWindowCounter, 'Anchor Mask Counter' => AnchorMaskCounter }
words = ->(text) { text.empty? ? [] : text.split(',').map { |item| Integer(item.strip, 10) } }

Given('unsigned keys {string}') do |text|
  @keys = words.call(text)
  @before = @keys.dup
  @original = @keys
end
When('I sort them with {string}') do |sorter|
  @route = sorters.fetch(sorter).sort!(@keys)
end
When('I sort them with the configured native Mean-Width wrapper') do
  require catalog.join('sorting/mean-width-pair-sort/ruby/lib/mean_width_pair_sort/native').to_s
  @route = MeanWidthPairSort::Native.load(ENV.fetch('MWPS_LIBRARY')).sort!(@keys)
end
Then('the same array holds {string}') do |text|
  raise "unexpected sorted keys: #{@keys}" unless @original.equal?(@keys) && @keys == words.call(text)
end
Then('the route is {string}') do |expected|
  raise "expected #{expected}, got #{@route}" unless @route == expected
end
When(/^"([^"]+)" counts phases for width (\d+) and capacity (\d+)$/) do |counter, w, c|
  @count = counters.fetch(counter).count(@keys, Integer(w), Integer(c))
end
Then(/^exactly (\d+) phases fit$/) do |expected|
  raise "wrong phase count: #{@count}" unless @count == Integer(expected)
end
Then('the input array is unchanged') do
  raise 'caller input changed' unless @keys == @before
end
