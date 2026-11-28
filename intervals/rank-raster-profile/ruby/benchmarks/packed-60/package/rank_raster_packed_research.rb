# frozen_string_literal: true

require 'rbconfig'
require_relative 'rank_raster_packed_research/fallback' unless defined?(::RankRasterProfile)
require 'rank_raster_packed_research/packed_rank_ext'

module RankRasterPackedResearch
  suffix = "/rank_raster_packed_research/packed_rank_ext.#{RbConfig::CONFIG.fetch('DLEXT')}"
  feature = $LOADED_FEATURES.reverse_each.find { |path| path.end_with?(suffix) }
  raise LoadError, 'cannot locate the loaded packed Rank Raster extension' unless feature
  LIBRARY_PATH = File.realpath(feature).freeze
  EXTENSION = ::PackedRankExtension::Library.new(LIBRARY_PATH)

  # Both representations use the measured extension. Arrays are packed on each call.
  def self.profile(ticks, width)
    EXTENSION.profile(ticks, width)
  end

  # Fiddle ships separately with some CRuby builds, including CRuby 4.
  def self.fiddle
    @fiddle ||= ::RankRasterProfile::Native.new(LIBRARY_PATH)
  end
end
