# frozen_string_literal: true
require "csv"
require_relative "../guarded_json_field"
abort "usage: run.rb GROUP_DIRECTORY ORACLE_JSON SEED" unless ARGV.length == 3
groups_dir, oracle_file, seed = ARGV
groups = JSON.parse(File.read(oracle_file)).fetch("groups")
rng = Random.new(Integer(seed))
api = if ENV["GUARDED_REFINEMENT_LIBRARY"]
  require_relative "../refined_json_field"
  RefinedJSONField
else
  GuardedJSONField
end
methods = api::METHODS
buffers = groups.map { |g| File.binread(File.join(groups_dir, "#{g.fetch('group')}.ndjson")).force_encoding("UTF-8") }
oracle = groups.map { |g| g.fetch("count") }
query = "PullRequestEvent"
rows = []
groups.each_index.to_a.shuffle(random: rng).each do |g|
  buf = buffers.fetch(g)
  # Verify that a library error cannot silently replace the batch parser in this comparison.
  unless GuardedJSONField.count_type(buf, query, method: :simdjson_strict) == oracle[g]
    abort "simdjson streaming path unavailable"
  end
  ([-1] + (0...9).to_a).each do |round|
    methods.shuffle(random: rng).each_with_index do |method, position|
      start = Process.clock_gettime(Process::CLOCK_MONOTONIC, :nanosecond)
      count = api.count_type(buf, query, method: method)
      elapsed = Process.clock_gettime(Process::CLOCK_MONOTONIC, :nanosecond) - start
      abort "#{method} mismatch in group #{g}" unless count == oracle[g]
      rows << [RUBY_DESCRIPTION, RubyVM::YJIT.enabled?, seed, g, round, position, method, count, elapsed] if round >= 0
    end
  end
end
csv = CSV.new($stdout)
csv << %w[ruby yjit seed group round position method count wall_ns]
rows.each { |row| csv << row }
