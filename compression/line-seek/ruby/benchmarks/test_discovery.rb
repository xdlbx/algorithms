# frozen_string_literal: true

require "tmpdir"
require_relative "discover"

bgzip = ARGV.fetch(0)
binary = ["", "\n", "\n\r\n\0\xFF\ntail".b, "lone\r".b]
dense = Array.new(901) { |i| "#{i}\r\n".b }
oversize = "x".b * (LineSeek::FRAME_BYTES + 3) + "\n".b
fixtures = binary + [dense.join, dense.first(600).join + oversize + dense.drop(600).join + "tail"]
Dir.mktmpdir do |root|
  fixtures.each_with_index do |raw, i|
    input = File.join(root, "#{i}.raw")
    File.binwrite(input, raw)
    lines, _, methods = Discovery.methods(input, File.join(root, "fixture-#{i}"), bgzip)
    queries = (0..lines.size + 1).flat_map do |first|
      [0, 1, 2, 31, 32, 33, lines.size + 1].map { |count| [first, count] }
    end
    Discovery.check_all(methods, lines, queries)
    puts "fixture #{i}: #{methods.size} methods × #{queries.size} exact-byte comparisons"
  end
end
