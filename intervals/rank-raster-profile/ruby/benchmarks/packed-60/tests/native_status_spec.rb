# frozen_string_literal: true

require 'rspec'
require 'tmpdir'
require 'rbconfig'
require 'objspace'
require_relative '../../../lib/rank_raster_profile'
require ENV.fetch('RANK_RUBY_EXTENSION')

RSpec.describe PackedRankExtension::Library do
  before(:context) do
    @dir = Dir.mktmpdir('rank-status-')
    cc = ENV.fetch('CC', 'cc')
    source = File.join(__dir__, 'status_library.c')
    @library, @missing = %w[complete incomplete].map { |name| File.join(@dir, "#{name}.#{RbConfig::CONFIG.fetch('DLEXT')}") }
    [[@library, []], [@missing, ['-DWITHOUT_CHALLENGE']]].each do |path, flags|
      raise 'Test-library build failed' unless system(cc, '-fPIC', '-shared', *flags, source, '-o', path)
    end
  end

  after(:context) { FileUtils.remove_entry(@dir) if @dir }
  let(:api) { described_class.new(@library) }
  let(:keys) { [0, 1, 3] }

  it 'builds the fallback histogram when a kernel requests sparse routing' do
    [keys, keys.pack('Q*').freeze].each do |input|
      expect(api.profile(input, 1)).to eq([[1, 1]])
    end
  end

  it 'maps a native argument error and allocator failure into Ruby exceptions' do
    expect { api.control(1, keys, 2) }.to raise_error(ArgumentError)
    expect { api.challenge(1, keys, 3) }.to raise_error(NoMemoryError)
  end

  it 'validates the returned entry count before decoding it' do
    expect { api.profile(keys, 4) }.to raise_error(RuntimeError, /capacity/)
  end

  it 'reports partial libraries and repeated initialization' do
    expect { api.control(9, keys, 2) }.to raise_error(ArgumentError)
    expect { api.challenge(0, keys, 2) }.to raise_error(ArgumentError)
    expect { described_class.new(@missing) }.to raise_error(LoadError, /rr_challenge/)
    expect { api.send(:initialize, @library) }.to raise_error(RuntimeError, /already initialized/)
    expect(ObjectSpace.memsize_of(api)).to be_positive
  end
end
