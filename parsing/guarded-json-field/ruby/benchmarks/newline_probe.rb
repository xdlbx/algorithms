# frozen_string_literal: true
# Run only after discovery. This measures LF enumeration, not the event API.
require "csv"
require "fiddle/import"
module Probe
  extend Fiddle::Importer
  dlload ENV.fetch("NEWLINE_LIBRARY")
  extern "uint64_t newline_positions(const char*, size_t, unsigned int)"
end

dir, seed = ARGV
rng = Random.new(Integer(seed))
csv = CSV.new($stdout)
csv << %w[seed group round method wall_ns]
(0...8).to_a.shuffle(random: rng).each do |g|
  data = File.binread(File.join(dir, "#{g}.ndjson"))
  expected = 0
  offset = 0
  data.each_line { |line| offset += line.bytesize; expected += offset if line.end_with?("\n") }
  (-1...9).each do |round|
    [0,1].shuffle(random: rng).each do |m|
      start = Process.clock_gettime(Process::CLOCK_MONOTONIC, :nanosecond)
      sum = Probe.newline_positions(data,data.bytesize,m)
      ns = Process.clock_gettime(Process::CLOCK_MONOTONIC, :nanosecond) - start
      abort "line positions differ" unless sum == expected
      csv << [seed,g,round,m,ns] unless round < 0
    end
  end
end
