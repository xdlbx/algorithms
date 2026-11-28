# frozen_string_literal: true

# Run before Minitest loads the adapter. Report only the benchmark adapter's
# Ruby branches and lines; native code has a separate LLVM denominator.
require 'coverage'
require 'json'
require 'minitest'
Coverage.start(lines: true, branches: true)
Minitest.after_run do
  source = File.expand_path('../panel.rb', __dir__)
  stats = Coverage.result.fetch(source)
  lines = stats.fetch(:lines).compact
  branches = stats.fetch(:branches).values.flat_map(&:values)
  report = { lines: [lines.count(&:positive?), lines.size],
             branches: [branches.count(&:positive?), branches.size] }
  File.write(ENV.fetch('RANK_COVERAGE_OUTPUT'), JSON.pretty_generate(report) + "\n")
end
require_relative '../test_extension'
