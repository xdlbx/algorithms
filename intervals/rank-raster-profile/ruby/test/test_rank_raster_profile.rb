# frozen_string_literal: true
require 'minitest/autorun'
require_relative 'cases'

class TestRankRasterProfile < Minitest::Test
  def test_exhaustive
    RankRasterCases.exhaustive { |xs, w, expected| assert_equal expected, RankRasterProfile.profile(xs, w) }
  end
  def test_boundaries
    RankRasterCases.boundaries { |xs, w, expected| assert_equal expected, RankRasterProfile.profile(xs, w) }
  end
  def test_large
    assert_equal [[1_000_000, 2**64-1]], RankRasterProfile.profile([73] * 1_000_000, 2**64-1)
    assert_equal [[60, 60]], RankRasterProfile.profile((0...100_000).to_a, 60)
  end
  def test_domain
    [0, -1, 2**64, 2.5].each { |w| assert_raises(ArgumentError) { RankRasterProfile.profile([], w) } }
  end
  def test_native_interface
    skip 'set RR_NATIVE to test the shared library' unless ENV['RR_NATIVE']
    RankRasterNativeCases.check(ENV.fetch('RR_NATIVE'))
  end
end
