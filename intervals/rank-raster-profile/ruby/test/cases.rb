# frozen_string_literal: true

require_relative '../lib/rank_raster_profile'

module RankRasterCases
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

module RankRasterNativeCases
  # RR_BENCHMARK adds an optional symbol to the companion shared library.
  # A production-only build still runs all of the public API checks.
  def self.check_study_controls(native, path)
    begin
      Fiddle.dlopen(path.to_s)['rr_control']
    rescue Fiddle::DLError
      return
    end

    max = 2**64 - 1
    ticks = [max - 7, max - 6, max - 1, max]
    expected = RankRasterCases.physical(ticks, 4)
    # Both calls go through Fiddle. The second reuses the resolved function.
    raise 'histogram control disagrees with physical bins' unless native.send(:control, 1, ticks, 4) == expected
    packed = ticks.pack('Q*').freeze
    raise 'banked control disagrees with physical bins' unless native.send(:control, 2, packed, 4) == expected
  end

  def self.check(path)
    native = RankRasterProfile::Native.new(path)
    [[], [0,0,1,3], [5,5], [0,123456789]].each do |xs|
      [3, 2**64-1].each do |w|
        want = RankRasterCases.physical(xs, w)
        raise unless native.profile(xs, w) == want && native.profile(xs.pack('Q*'), w) == want
      end
    end
    [-> { native.profile([0,1], 0) }, -> { native.profile('abc', 3) }].each do |bad|
      begin
        bad.call
      rescue ArgumentError
        next
      end
      raise 'expected an argument error'
    end
    check_study_controls(native, path)
    # Fault injection tests the two ABI status translations without exhausting memory.
    [[2, ArgumentError], [3, NoMemoryError]].each do |status, error|
      begin
        native.send(:invoke, ->(*) { status }, [], [0,1,3], 2)
      rescue error
        next
      end
      raise 'expected the native error'
    end
  end
end
