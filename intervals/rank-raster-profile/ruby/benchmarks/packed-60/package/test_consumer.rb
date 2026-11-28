# frozen_string_literal: true

require 'rank_raster_packed_research'

use_fiddle = ARGV.delete('--fiddle')
abort 'Usage: ruby test/consumer.rb [--fiddle]' unless ARGV.empty?
bindings = [RankRasterPackedResearch, RankRasterPackedResearch::EXTENSION]
bindings << RankRasterPackedResearch.fiddle if use_fiddle

# Assign each event directly to its physical bin at each origin.
def physical(ticks, width)
  peaks = (0...width).map do |phase|
    ticks.map { |x| (x - phase).div(width) }.tally.values.max || 0
  end
  peaks.tally.sort
end

max = (1 << 64) - 1
samples = [
  [[], 7], [[max], 3], [[5, 5, 5], 5], [[0, 1, 4, 4], 4],
  [[max - 3, max - 2, max - 2, max], 3], [[0, 4_194_305, max], 11],
  [(0...512).map { |i| i / 3 }, 60]
]
bindings.each do |api|
  samples.each do |ticks, width|
    expected = physical(ticks, width)
    [ticks, ticks.pack('Q*').freeze].each do |input|
      raise "wrong profile for width #{width}" unless api.profile(input, width) == expected
    end
  end
  [[], ''.b.freeze].each do |input|
    raise 'full uint64 width failed' unless api.profile(input, max) == [[0, max]]
  end
  [[[], 0], [[], max + 1], ["x".b.freeze, 1]].each do |input, width|
    begin
      api.profile(input, width)
    rescue ArgumentError
      next
    end
    raise 'invalid width or incomplete packed word accepted'
  end
end
raise 'wrong dense C extension method' unless RankRasterPackedResearch::EXTENSION.method(:profile).source_location.nil?
raise 'Ruby fallback unavailable' unless RankRasterProfile.profile([0, 1000, 1001], 8) == physical([0, 1000, 1001], 8)
puts "#{bindings.size} packed bindings passed direct physical-bin checks on Array and frozen String; fallback passed."
