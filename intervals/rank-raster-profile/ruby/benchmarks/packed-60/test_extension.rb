# frozen_string_literal: true
require 'minitest/autorun'
require_relative 'panel'

class TestPackedExtension < Minitest::Test
  MAX = (1 << 64) - 1
  LIBRARY = ENV.fetch('RANK_RUBY_LIBRARY')
  PANEL = PackedStudy.methods(LIBRARY)
  NATIVE_METHODS = %w[rank hist bank4 bank8 merge chronological shared4 shared8 shared16
                      explicit4 explicit8 explicit16 rolling fused explicit8-u32 explicit8-scalar].freeze

  # Assign each timestamp to a physical bin at each phase where the assignment
  # changes. Ruby's div floors a negative starting coordinate exactly.
  def physical(keys, width)
    cuts = ([0, width] + keys.map { |x| x % width + 1 }).uniq.sort
    hist = Hash.new(0)
    cuts.each_cons(2) do |start, stop|
      counts = Hash.new(0)
      keys.each { |x| counts[(x - start).div(width)] += 1 }
      hist[counts.values.max || 0] += stop - start
    end
    hist.sort
  end

  def check(keys, width, expected = nil, offset: 0)
    expected ||= physical(keys, width)
    bytes = keys.pack('Q*')
    if offset.positive?
      backing = (("\xAB".b * offset) + bytes + "\xFF".b).freeze
      bytes = backing.byteslice(offset, bytes.bytesize)
    end
    [keys.freeze, bytes.freeze].each do |input|
      PANEL.each do |name, operation|
        assert_equal expected, operation.call(input, width), "#{name} #{input.class} n=#{keys.size}, w=#{width}"
      end
    end
  end

  def test_registry
    names = %w[folded-scan peak-pair pure-histogram pure-rank residue-sweep]
    %w[ext fiddle].each { |prefix| names.concat(NATIVE_METHODS.map { |name| "#{prefix}-#{name}" }) }
    assert_equal names.sort, PANEL.keys.sort
  end

  def test_small_domain
    (0..5).each do |n|
      (0..4).to_a.repeated_combination(n) do |keys|
        [1, 2, 3, 5, 8].each { |width| check(keys.dup, width) }
      end
    end
  end

  def test_extrema_duplicates_and_offsets
    random = Random.new(0x603b)
    100.times do |i|
      span = [30, 75, 1200, 20_000].sample(random: random)
      base = [0, 1 << 63, MAX - span].sample(random: random)
      keys = Array.new(random.rand(6..90)) { base + random.rand(0..span) }.sort
      width = [1, 5, 15, 16, 17, 59, 60, 61, 721, 65_536, MAX].sample(random: random)
      check(keys, width, offset: (i % 7) + 1)
    end
    [1, 63, (1 << 63), MAX].each { |width| check([0, 0, 2, 1 << 63, MAX - 1, MAX], width) }
    [65_535, 65_536].each do |size|
      # Exactly three populated sites; two phases can be checked analytically.
      part = size / 3
      keys = [5] * part + [6] * part + [7] * (size - 2 * part)
      want = [[2 * part, 1], [size - part, 1]].group_by(&:first).map { |peak, entries| [peak, entries.size] }.sort
      check(keys, 2, want)
    end
  end

  def test_invalid_width_and_packed_sizes
    PANEL.each do |name, call|
      [0, -1, 1 << 64, 1.5, nil].each do |bad|
        assert_raises(ArgumentError, name) { call.call(''.b.freeze, bad) }
      end
      [1, 7, 9, 15, 65].each do |length|
        assert_raises(ArgumentError, name) { call.call(('x'.b * length).freeze, 60) }
      end
    end
  end

  def test_allocator_and_mode_errors
    api = PackedRankExtension::Library.new(LIBRARY)
    assert_raises(ArgumentError) { api.control(0, [], 1) }
    assert_raises(ArgumentError) { api.challenge(8, [], 1) }
    assert_raises(ArgumentError) { api.profile([8, 7], 2) }
    assert_raises(TypeError) { api.profile(Object.new, 3) }
    assert_raises(RuntimeError) { PackedRankExtension::Library.allocate.profile([], 4) }
    assert_raises(LoadError) { PackedRankExtension::Library.new(File.join(__dir__, 'missing-library')) }
  end

  def test_gc_pressure_in_conversion_and_result_construction
    # The capacity is large enough to put scratch output on the Ruby-managed
    # allocation path. Force collections around packing and while forming pairs.
    keys = Array.new(700) { |i| (i / 3) * 2 }
    want = physical(keys, 193)
    api = PackedRankExtension::Library.new(LIBRARY)
    packed = keys.pack('Q*').freeze
    GC.start
    GC.compact if GC.respond_to?(:compact)
    original = GC.stress
    begin
      GC.stress = true
      assert_equal want, api.profile(keys, 193)
      assert_equal want, api.challenge(2, packed, 193)
    ensure
      GC.stress = original
    end
    assert_equal keys, packed.unpack('Q*')
  end

  def test_million_event_output
    # Four runs of 250,000 consecutive equal timestamps produce a two-run peak
    # for each of the two integer phases.
    keys = (0...4).flat_map { |j| [MAX - 3 + j] * 250_000 }
    check(keys, 2, [[500_000, 2]], offset: 3)
  end
end
