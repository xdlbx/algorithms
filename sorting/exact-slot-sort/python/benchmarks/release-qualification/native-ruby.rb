# Add the ordinary-Array loader and identical-conversion standard-sort control.
repo, candidate, control, manifest, output = ARGV
require File.join(repo,'sorting/exact-slot-sort/ruby/benchmarks/benchmark.rb')
require File.join(repo,'sorting/mean-width-pair-sort/ruby/lib/mean_width_pair_sort/native.rb')
enhanced = SORTERS.merge('public-native'=> MeanWidthPairSort::Native.load(candidate),
  'same-loader-std-sort'=>MeanWidthPairSort::Native.load(control))
Object.send(:remove_const,:SORTERS)
Object.const_set(:SORTERS, enhanced.freeze)
benchmark(manifest,output)
