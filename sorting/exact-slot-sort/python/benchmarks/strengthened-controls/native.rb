repo, build, manifest, output = ARGV
require File.join(repo,'sorting/exact-slot-sort/ruby/benchmarks/benchmark.rb')
require File.join(repo,'sorting/mean-width-pair-sort/ruby/lib/mean_width_pair_sort/native.rb')
libs = Dir[File.join(build,'*.so')].sort.to_h {|path| [File.basename(path,'.so'),MeanWidthPairSort::Native.load(path)] }
enhanced = SORTERS.merge(libs)
Object.send(:remove_const,:SORTERS)
Object.const_set(:SORTERS,enhanced.freeze)
benchmark(manifest,output)
