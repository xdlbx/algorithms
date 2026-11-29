# frozen_string_literal: true
require "fiddle/import"
require "json"

module GuardedJSONField
  module Native
    extend Fiddle::Importer
    dlload ENV.fetch("GUARDED_JSON_LIBRARY")
    extern "int64_t gj_count(unsigned int, const char*, size_t, const char*, size_t)"
  end

  METHODS = %i[guarded plain simdjson rapidjson sparser raw_union walker ruby_json].freeze
  NATIVE = METHODS.first(7).each_with_index.to_h.merge(simdjson_strict: 7).freeze

  def self.count_type(ndjson, value, method: :guarded)
    if method == :ruby_json
      return ndjson.each_line.count do |line|
        begin
          JSON.parse(line, max_nesting: false)["type"] == value
        rescue JSON::ParserError, SystemStackError, RangeError
          count_type(line, value, method: :walker) == 1
        end
      end
    end
    count = Native.gj_count(NATIVE.fetch(method), ndjson, ndjson.bytesize, value, value.bytesize)
    raise "native lookup failed for #{method}" if count < 0
    count
  end
end
