# frozen_string_literal: true

require_relative '../lib/peak_pair_profile'

module PeakPairCases
  module_function

  def physical(xs, w)
    cuts = ([0, w] + xs.map { |x| x % w + 1 }).uniq.sort
    areas = Hash.new(0)
    cuts.each_cons(2) do |phase, stop|
      sizes = xs.map { |x| (x - phase).div(w) }.tally.values
      areas[sizes.max || 0] += stop - phase
    end
    areas.sort
  end

  def exhaustive
    (0..6).each do |n|
      (0..6).to_a.repeated_combination(n) do |xs|
        [1, 2, 3, 4, 7, 9].each { |w| yield(xs, w, physical(xs, w)) }
      end
    end
  end

  def boundaries
    rng = Random.new(314_2026)
    900.times do |i|
      w = [1, 3, 64, 4095, 4096, 4097, 2**63+1, 2**64-1].sample(random: rng)
      base = [0, 2**63, 2**64-100_000].sample(random: rng)
      xs = Array.new(i % 55) { base + rng.rand(8192) }.sort
      yield xs, w, physical(xs, w)
    end
  end
end

module PeakPairProfileEdges
  def self.check
      raise unless PeakPairProfile.send(:sparse, [1, 8], 8, 1, [[0,0,1,2,0,0]], 0, 1) == [[1,1]]
      begin
        PeakPairProfile.profile([], 0)
      rescue ArgumentError
        return
      end
      raise 'invalid width accepted'
  end
end
