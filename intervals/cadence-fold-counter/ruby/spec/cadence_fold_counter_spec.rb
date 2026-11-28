# frozen_string_literal: true
require_relative '../test/cases'
RSpec.describe CadenceFoldCounter do
  it 'counts exactly the capacity-safe grid origins, including huge grids' do
    CadenceCases.each { |xs,w,c,expected| expect(described_class.count(xs,w,c)).to eq(expected) }
  end
  it('handles a constant projection and invalid domain') { CadenceFoldCounterEdges.check }
end
