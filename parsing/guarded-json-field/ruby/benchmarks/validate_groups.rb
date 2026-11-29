# frozen_string_literal: true
require "digest"
if ENV.key?("GUARDED_DUAL_LIBRARY")
  require_relative "dual_width_api"
  api = DualWidthAPI
else
  require_relative "replication_api"
  api = ReplicationAPI
end

abort "usage: validate_groups.rb GROUP_DIRECTORY ORACLE_JSON" unless ARGV.size == 2
groups, oracle = ARGV
metadata = JSON.parse(File.read(oracle))
metadata.fetch("groups").each do |g|
  name = g.fetch("group")
  bytes = File.binread(File.join(groups, "#{name}.ndjson")).force_encoding("UTF-8")
  abort "group #{name} hash mismatch" unless Digest::SHA256.hexdigest(bytes) == g.fetch("sha256")
  (api::METHODS + [:simdjson_strict]).each do |method|
    got = api.count_type(bytes, "PullRequestEvent", method: method)
    abort "#{name}: #{method} returned #{got}" unless got == g.fetch("count")
  end
end
puts "#{metadata.fetch('phase')}: every method matched the independent group counts"
