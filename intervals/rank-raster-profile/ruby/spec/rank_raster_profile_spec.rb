# frozen_string_literal: true
require_relative '../test/cases'

RSpec.describe RankRasterProfile do
  it 'accounts for every phase of a translated grid with repeated sorted events' do
    RankRasterCases.exhaustive { |xs, w, expected| expect(described_class.profile(xs, w)).to eq(expected) }
  end
  it 'handles unsigned boundaries and sparse width domains' do
    RankRasterCases.boundaries { |xs, w, expected| expect(described_class.profile(xs, w)).to eq(expected) }
  end
  it 'preserves phase counts across the native boundary' do
    skip 'set RR_NATIVE to test the shared library' unless ENV['RR_NATIVE']
    RankRasterNativeCases.check(ENV.fetch('RR_NATIVE'))
  end
  it('rejects an invalid width') { expect { described_class.profile([], 0) }.to raise_error(ArgumentError) }
end
