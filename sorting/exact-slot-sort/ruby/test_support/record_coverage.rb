# frozen_string_literal: true
# Reproduce the two framework coverage runs for every port in isolated Ruby processes.
require 'csv'
require 'rbconfig'
require 'tmpdir'

repo = File.expand_path('../../../..', __dir__)
tool = File.join(__dir__, 'measure.rb')
destination = ARGV.fetch(0, File.join(__dir__, 'coverage.csv'))
result = []
Dir.mktmpdir do |tmp|
  Dir.glob(File.join(repo, '{sorting,intervals}', '*', 'ruby')).sort.each do |folder|
    slug = File.basename(File.dirname(folder))
    %w[minitest rspec].each do |framework|
      output = File.join(tmp, "#{slug}-#{framework}.csv")
      ok = system({'RUBY_COVERAGE_CSV'=>output}, RbConfig.ruby, tool, framework, chdir: folder)
      abort "contract failed: #{slug} #{framework}" unless ok
      result.concat(CSV.read(output, headers: true).to_a.drop(1))
    end
  end
end
headers = %w[algorithm framework file source_sha256 lines_hit lines_total branches_hit branches_total missed_lines missed_branches]
CSV.open(destination, 'w') { |f| f << headers; result.sort.each { |r| f << r } }
puts "Recorded #{result.length} file/framework measurements in #{destination}"
