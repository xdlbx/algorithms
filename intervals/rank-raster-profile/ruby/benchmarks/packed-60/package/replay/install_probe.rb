# frozen_string_literal: true

require 'csv'
require 'digest'
require 'json'
require 'rbconfig'
require 'rubygems/package'
require 'tmpdir'
require 'rank_raster_packed_research'
require 'fiddle'
spec = Gem.loaded_specs.fetch('rank-raster-packed-research')
fallback = File.join(spec.full_gem_path, 'lib/rank_raster_packed_research/fallback.rb')
# Check the cached source archive against every installed source, including its README.
Dir.mktmpdir('rank-raster-package-seal-') do |dir|
  gem = Gem::Package.new(spec.cache_file)
  gem.extract_files(dir)
  gem.contents.each do |name|
    original = File.join(dir, name)
    next unless File.file?(original)
    raise "installed source differs: #{name}" unless Digest::SHA256.file(original) == Digest::SHA256.file(File.join(spec.full_gem_path, name))
  end
end
cppconf = RbConfig::CONFIG
paths = {'source_gem' => spec.cache_file, 'native_object' => RankRasterPackedResearch::LIBRARY_PATH,
         'installed_fallback' => fallback, 'facade' => RankRasterPackedResearch.method(:profile).source_location.first,
         'fiddle_gem' => Gem.loaded_specs.fetch('fiddle').cache_file,
         'fiddle_object' => $LOADED_FEATURES.find { |p| p.end_with?("/fiddle.#{cppconf.fetch('DLEXT')}") },
         'ruby_executable' => RbConfig.ruby}
raise 'expected package installed in GEM_HOME' unless File.realpath(spec.full_gem_path).start_with?(File.realpath(Gem.dir) + '/')
raise 'actual Fiddle entry did not come from installed fallback' unless File.identical?(RankRasterPackedResearch.fiddle.method(:profile).source_location.first, fallback)
puts JSON.generate({name: spec.full_name, ruby: RUBY_DESCRIPTION, fiddle: Fiddle::VERSION, csv: CSV::VERSION,
                    arch: cppconf.fetch('arch'), cc: cppconf.fetch('CC'), cxx: cppconf.fetch('CXX'),
                    yjit: RubyVM::YJIT.enabled?, object_basename: File.basename(RankRasterPackedResearch::LIBRARY_PATH),
                    installed_object: RankRasterPackedResearch::LIBRARY_PATH,
                    sha256: paths.transform_values { |path| Digest::SHA256.file(path).hexdigest }})
