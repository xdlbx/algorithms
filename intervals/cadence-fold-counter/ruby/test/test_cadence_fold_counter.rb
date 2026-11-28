# frozen_string_literal: true
require 'minitest/autorun'
require_relative 'cases'
class TestCadenceFold < Minitest::Test
  def test_against_occupancy
    CadenceCases.each { |xs,w,c,expected| assert_equal expected, CadenceFoldCounter.count(xs,w,c) }
  end
  def test_large
    assert_equal 1, CadenceFoldCounter.count((0...1_000_000).to_a,1,1)
    assert_equal 0, CadenceFoldCounter.count([3]*1_000_000,2**64-1,7)
  end
  def test_internal_boundaries
    CadenceFoldCounterEdges.check
  end
end
