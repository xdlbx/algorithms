# frozen_string_literal: true
require_relative "guarded_json_field"

module RefinedJSONField
  module Native
    extend Fiddle::Importer
    dlload ENV.fetch("GUARDED_REFINEMENT_LIBRARY")
    extern "int64_t gj_refined(unsigned int, const char*, size_t, const char*, size_t)"
  end
  ADDED = %i[guarded_neon plain_neon walker_neon].freeze
  METHODS = (GuardedJSONField::METHODS + ADDED).freeze
  def self.count_type(ndjson, value, method: :guarded_neon)
    ix = ADDED.index(method)
    return GuardedJSONField.count_type(ndjson,value,method: method) unless ix
    count = Native.gj_refined(ix, ndjson, ndjson.bytesize, value, value.bytesize)
    raise "native lookup failed for #{method}" if count < 0
    count
  end
end
