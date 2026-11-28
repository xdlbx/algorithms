# frozen_string_literal: true

repo, library = ARGV
require File.join(repo, 'sorting/mean-width-pair-sort/ruby/lib/mean_width_pair_sort/native')
sorter = MeanWidthPairSort::Native.load(library)
[
  ['negative', [9,-1,0], RangeError],
  ['above_uint64', [9,2**64,0], RangeError],
  ['float', [9,1.5,0], TypeError],
  ['nil', [9,nil,0], TypeError],
  ['wrong_container', '32', TypeError],
  ['frozen_array', [3,2].freeze, FrozenError]
].each do |name, value, expected|
  before = value.dup
  begin
    sorter.sort!(value)
    raise 'invalid input accepted'
  rescue expected => error
    raise 'invalid input changed' unless value == before
    puts ['ruby', name, error.class.name, 'pass'].join(',')
  end
end
