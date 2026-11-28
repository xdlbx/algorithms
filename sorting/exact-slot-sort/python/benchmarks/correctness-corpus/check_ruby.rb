# frozen_string_literal: true

repo, corpus, native = ARGV
require File.join(repo, 'sorting/exact-slot-sort/ruby/benchmarks/support')
require File.join(repo, 'sorting/mean-width-pair-sort/ruby/lib/mean_width_pair_sort/native')
methods = SORTERS.values + [MeanWidthPairSort::Native.load(native)]
labels = %w[trivial placed range_fallback collision_fallback repaired pairs]
File.open(corpus, 'rb') do |file|
  raise 'invalid corpus header' unless file.read(8) == 'SRTQA001'
  ordinal = 0
  while (header = file.read(9))
    raise 'truncated case' unless header.bytesize == 9
    n, *routes = header.unpack('V C5')
    keys = (n.zero? ? ''.b : file.read(n*8)).unpack('Q<*')
    expected = (n.zero? ? ''.b : file.read(n*8)).unpack('Q<*')
    raise 'truncated vector' unless keys.length == n && expected.length == n
    observed = methods.each_with_index.map do |fn, i|
      data = keys.dup
      route = fn.sort!(data)
      raise "case #{ordinal}, method #{i}, route #{route}" unless data == expected && route == labels[routes[[i,4].min]]
      route
    end
    puts ([ordinal] + observed).join(',')
    ordinal += 1
  end
end
