# frozen_string_literal: true
require 'minitest/autorun'
require_relative 'cases'

class TestPeakPairProfile < Minitest::Test
  def test_exhaustive
    PeakPairCases.exhaustive { |xs, w, expected| assert_equal expected, PeakPairProfile.profile(xs, w) }
  end
  def test_boundaries
    PeakPairCases.boundaries { |xs, w, expected| assert_equal expected, PeakPairProfile.profile(xs, w) }
  end
  def test_large
    assert_equal [[1_000_000, 2**64-1]], PeakPairProfile.profile([73] * 1_000_000, 2**64-1)
    assert_equal [[60, 60]], PeakPairProfile.profile((0...100_000).to_a, 60)
  end
  def test_domain
    [0, -1, 2**64, 2.5].each { |w| assert_raises(ArgumentError) { PeakPairProfile.profile([], w) } }
  end
  def test_internal_boundaries
    PeakPairProfileEdges.check
  end
end
