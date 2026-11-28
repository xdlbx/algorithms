# frozen_string_literal: true

# Run from one algorithm's ruby/ directory with "ruby PATH/measure.rb minitest|rspec".
require 'coverage'
require 'csv'
require 'digest'
require 'fileutils'

framework, = ARGV
abort 'usage: ruby PATH/measure.rb minitest|rspec' unless %w[minitest rspec].include?(framework)
ARGV.clear
project = File.realpath(Dir.pwd)
slug = File.basename(File.dirname(project))
name = slug.tr('-', '_')
sources = [File.join(project, 'lib', name+'.rb')]
if slug == 'mean-width-pair-sort' && ENV.key?('MWPS_NATIVE_LIB')
  sources << File.join(project, 'lib', name, 'native.rb')
end
Coverage.start(lines: true, branches: true)
at_exit do
  # minitest/autorun registers after this handler and runs its cases first.
  results = Coverage.result
  rows = sources.map do |path|
    data = results.fetch(path)
    lines = data.fetch(:lines)
    branches = data.fetch(:branches).values.flat_map(&:to_a)
    missed = branches.filter_map do |(kind, _id, from, col, to, end_col), hits|
      "#{kind}@#{from}.#{col}-#{to}.#{end_col}" if hits.zero?
    end
    [slug, framework, path.delete_prefix(project+'/'), Digest::SHA256.file(path).hexdigest,
     lines.compact.count(&:positive?), lines.compact.length, branches.count { |_kind, hits| hits.positive? },
     branches.length, lines.each_index.select { |i| lines[i] == 0 }.map { |i| i+1 }.join('|'), missed.join('|')]
  end
  headers = %w[algorithm framework file source_sha256 lines_hit lines_total branches_hit branches_total missed_lines missed_branches]
  if ENV.key?('RUBY_COVERAGE_CSV')
    path = ENV.fetch('RUBY_COVERAGE_CSV')
    CSV.open(path, 'w') { |f| f << headers; rows.each { |r| f << r } }
  else
    puts CSV.generate { |f| f << headers; rows.each { |r| f << r } }
  end
end
if framework == 'rspec'
  require 'rspec/core'
  exit RSpec::Core::Runner.run(['spec'])
else
  load File.join(project, 'test', 'test_'+name+'.rb')
end
