# frozen_string_literal: true
require_relative '../controls'

# All methods accept a sorted uint64 Array or a native-endian packed String.
# Ordinary Arrays are packed inside each Fiddle/extension call. The C extension
# and Fiddle resolve identical function addresses from the same explicit library.
# No fixture data is cached. Freeze a packed String before sharing it across threads.
module PackedStudy
  LEGACY = %w[hist bank4 bank8 merge chronological shared4 shared8 shared16].freeze
  CHALLENGE = %w[explicit4 explicit8 explicit16 rolling fused explicit8-u32 explicit8-scalar].freeze

  class FiddleLibrary < RankRasterProfile::Native
    def initialize(path)
      super
      @challenge = Fiddle::Function.new(@library['rr_challenge'],
                                        [Fiddle::TYPE_INT] + @signature, Fiddle::TYPE_INT)
    end

    public :control

    def challenge(mode, ticks, width)
      invoke(@challenge, [mode], ticks, width)
    end
  end

  def self.methods(library)
    require ENV.fetch('RANK_RUBY_EXTENSION', 'packed_rank_ext')
    ffi = FiddleLibrary.new(library)
    ext = PackedRankExtension::Library.new(library.to_s)
    panel = RasterBindingControls.methods(nil, false).transform_values do |original|
      lambda do |ticks, width|
        unless width.is_a?(Integer) && width.between?(1, RankRasterProfile::MAX)
          raise ArgumentError, 'width must be a positive uint64'
        end
        if ticks.is_a?(String) && !(ticks.bytesize % 8).zero?
          raise ArgumentError, 'incomplete uint64 tick'
        end
        original.call(ticks, width)
      end
    end
    { 'ext' => ext, 'fiddle' => ffi }.each do |adapter, api|
      panel["#{adapter}-rank"] = api.method(:profile)
      LEGACY.each_with_index do |name, i|
        panel["#{adapter}-#{name}"] = ->(ticks, width) { api.control(i + 1, ticks, width) }
      end
      CHALLENGE.each_with_index do |name, i|
        panel["#{adapter}-#{name}"] = ->(ticks, width) { api.challenge(i + 1, ticks, width) }
      end
    end
    panel
  end
end
