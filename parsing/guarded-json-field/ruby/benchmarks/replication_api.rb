# frozen_string_literal: true
require_relative "../refined_json_field"

module ReplicationAPI
  module Native
    extend Fiddle::Importer
    dlload ENV.fetch("GUARDED_NOSJ_LIBRARY")
    extern "int64_t gj_nosj(unsigned int, const char*, size_t, const char*, size_t)"
  end

  NOSJ = %i[nosj_memchr nosj_neon].freeze
  METHODS = (RefinedJSONField::METHODS + NOSJ).freeze

  def self.count_type(buffer, query, method: :guarded_neon)
    framer = NOSJ.index(method)
    return RefinedJSONField.count_type(buffer, query, method: method) unless framer
    count = Native.gj_nosj(framer, buffer, buffer.bytesize, query, query.bytesize)
    raise "NOSJ lookup failed for #{method}" if count.negative?
    count
  end
end
