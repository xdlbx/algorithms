require 'mean_width_pair_sort/native'
sorter = MeanWidthPairSort::Native.load(ARGV.fetch(0))
0.upto(6) do |n|
  [0,1,3,2**64-1].repeated_permutation(n) do |values|
    keys = values.dup
    aliased = keys
    oracle = keys.dup
    raise 'route' unless sorter.sort!(keys) == MeanWidthPairSort.sort!(oracle)
    raise 'contents' unless aliased.equal?(keys) && keys == oracle && keys == values.sort
  end
end
[-1,2**64,1.5,nil].each do |invalid|
  keys = [9,invalid,0]
  begin
    sorter.sort!(keys)
    raise 'invalid input accepted'
  rescue RangeError,TypeError
    raise 'invalid input changed' unless keys == [9,invalid,0]
  end
end
begin
  sorter.sort!([3,2].freeze)
  raise 'frozen Array accepted'
rescue FrozenError
end
puts 'Ruby checked 5,461 value sequences, routes, aliasing, invalid and frozen calls'
