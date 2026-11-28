# frozen_string_literal: true

require 'fileutils'
require 'rubygems/package'
require 'tmpdir'

abort 'Usage: ruby package/build.rb OUTPUT_DIRECTORY' unless ARGV.length == 1
output = File.expand_path(ARGV.fetch(0))
FileUtils.mkdir_p(output)
study = File.expand_path('..', __dir__)
leaf = File.expand_path('../../..', study)
name = 'rank-raster-packed-research'
version = '0.1.0.pre.1'
ext = 'ext/rank_raster_packed_research'
files = {
  'README.md' => File.join(__dir__, 'README.md'),
  'lib/rank_raster_packed_research.rb' => File.join(__dir__, 'rank_raster_packed_research.rb'),
  'lib/rank_raster_packed_research/fallback.rb' => File.join(leaf, 'ruby/lib/rank_raster_profile.rb'),
  'test/consumer.rb' => File.join(__dir__, 'test_consumer.rb'),
  "#{ext}/extconf.rb" => File.join(__dir__, 'extconf.rb'),
  "#{ext}/packed_rank_ext.c" => File.join(study, 'ext/packed_rank_ext.c'),
  "#{ext}/challenge.cpp" => File.join(study, 'challenge.cpp'),
  "#{ext}/rank_raster.cpp" => File.join(leaf, 'cpp/native/rank_raster.cpp'),
  "#{ext}/rank_raster.h" => File.join(leaf, 'cpp/native/rank_raster.h')
}

spec = Gem::Specification.new do |s|
  s.name = name
  s.version = version
  s.summary = 'Local research build of Rank Raster Profile for packed CRuby inputs.'
  s.description = 'Builds the measured packed-input binding and native kernel from source, with the Ruby sparse fallback.'
  s.authors = ['Algorithm study contributors']
  s.homepage = 'https://github.com/xdlbx/algorithms'
  s.required_ruby_version = '>= 3.0'
  s.require_paths = ['lib']
  s.files = files.keys.sort
  s.extensions = ["#{ext}/extconf.rb"]
  s.metadata = { 'allowed_push_host' => 'https://research.invalid' }
end

ENV['SOURCE_DATE_EPOCH'] ||= '0'
Dir.mktmpdir('rank-raster-packed-gem-') do |stage|
  Dir.chdir(stage) do
    files.each do |dest, src|
      FileUtils.mkdir_p(File.dirname(dest))
      FileUtils.copy_file(src, dest)
    end
    filename = Gem::Package.build(spec)
    FileUtils.copy_file(filename, File.join(output, filename))
    puts File.join(output, filename)
  end
end
