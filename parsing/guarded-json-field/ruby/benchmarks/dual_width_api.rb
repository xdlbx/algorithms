# frozen_string_literal: true
require_relative "../refined_json_field"

module DualWidthAPI
  module Native
    extend Fiddle::Importer
    dlload ENV.fetch("GUARDED_DUAL_LIBRARY")
    extern "int64_t gj_dual(unsigned int, const char*, size_t, const char*, size_t)"
  end

  ADDED = %i[dual_packed dual_plain].freeze
  METHODS = (ADDED + RefinedJSONField::ADDED).freeze

  def self.count_type(buffer, query, method: :dual_packed)
    kind = ADDED.index(method)
    return RefinedJSONField.count_type(buffer, query, method: method) unless kind
    count = Native.gj_dual(kind, buffer, buffer.bytesize, query, query.bytesize)
    raise "dual-width lookup failed for #{method}" if count.negative?
    count
  end
end
