# frozen_string_literal: true

require 'digest'
require 'rank_raster_packed_research'

spec = Gem.loaded_specs.fetch('rank-raster-packed-research')
installed = File.join(spec.full_gem_path, 'lib/rank_raster_packed_research/fallback.rb')
source = File.realpath('../../../lib/rank_raster_profile.rb', File.expand_path('..', __dir__))
raise 'installed/source fallback differ' unless Digest::SHA256.file(installed) == Digest::SHA256.file(source)
raise 'incorrect installed fallback' unless File.identical?(RankRasterProfile.method(:profile).source_location.first, installed)
# The original control panel requires this byte-identical file by its checkout path.
# Mark that copy as satisfied so its definitions do not replace the installed methods.
$LOADED_FEATURES << source unless $LOADED_FEATURES.include?(source)
require_relative '../../panel'

module InstalledPanel
  def methods(library)
    raise 'multiple native binaries' unless File.identical?(library, RankRasterPackedResearch::LIBRARY_PATH) &&
                                            File.identical?(library, ENV.fetch('RANK_RUBY_EXTENSION'))
    panel = super
    panel['ext-rank'] = RankRasterPackedResearch.method(:profile)
    panel['fiddle-rank'] = RankRasterPackedResearch.fiddle.method(:profile)
    panel
  end
end
PackedStudy.singleton_class.prepend(InstalledPanel)

at_exit do
  next if $!
  file = File.join(ARGV.fetch(0), 'receipt.json')
  receipt = JSON.parse(File.read(file))
  receipt['pid'] = Process.pid
  receipt['source_gem_sha256'] = Digest::SHA256.file(spec.cache_file).hexdigest
  receipt['fallback_sha256'] = Digest::SHA256.file(installed).hexdigest
  File.write(file, JSON.pretty_generate(receipt) + "\n")
end
