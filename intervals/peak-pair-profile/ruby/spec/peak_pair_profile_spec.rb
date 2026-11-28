# frozen_string_literal: true
require_relative '../test/cases'

RSpec.describe PeakPairProfile do
  it 'accounts for every phase of a translated grid with repeated sorted events' do
    PeakPairCases.exhaustive { |xs, w, expected| expect(described_class.profile(xs, w)).to eq(expected) }
  end
  it 'handles unsigned boundaries and sparse width domains' do
    PeakPairCases.boundaries { |xs, w, expected| expect(described_class.profile(xs, w)).to eq(expected) }
  end
  it('handles a constant projection and invalid domain') { PeakPairProfileEdges.check }
end
