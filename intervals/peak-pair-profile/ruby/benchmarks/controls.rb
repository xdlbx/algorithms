# frozen_string_literal: true

require_relative '../lib/peak_pair_profile'
require_relative 'folded_scan'

module ProfileControls
  module_function

  def sweep(xs, w)
    return [[0, w]] if xs.empty?
    bins = Hash.new(0)
    moves = []
    xs.each do |x|
      b, r = x.divmod(w)
      bins[b] += 1
      moves << [r + 1, b] if r + 1 < w
    end
    freq = Hash.new(0)
    bins.each_value { |v| freq[v] += 1 }
    peak = bins.values.max
    areas = Hash.new(0)
    last = 0
    moves.sort!.each do |phase, b|
      if phase != last
        peak -= 1 while freq[peak].zero?
        areas[peak] += phase - last
        last = phase
      end
      a, z = bins[b], bins[b - 1]
      bins[b] = a - 1
      bins[b - 1] = z + 1
      freq[a] -= 1
      freq[a - 1] += 1
      freq[z] -= 1
      freq[z + 1] += 1
      peak = z + 1 if z + 1 > peak
    end
    peak -= 1 while freq[peak].zero?
    areas[peak] += w - last
    areas.sort
  end

  def aligned(xs, w, prune = true)
    return [[0, w]] if xs.empty?
    starts = {}
    i = maximum = 0
    while i < xs.size
      b = xs[i] / w
      last = PeakPairProfile.send(:lower_bound, xs, (b + 1) * w, i + 1)
      maximum = [maximum, last - i].max
      starts[b] = starts[b - 1] = true
      i = last
    end
    floor = prune ? (maximum + 1) / 2 : 0
    pairs = PeakPairProfile.send(:pair_ranges, xs, w, starts.keys, floor)
    PeakPairProfile.send(:envelope, xs, w, floor, pairs)
  end
end
