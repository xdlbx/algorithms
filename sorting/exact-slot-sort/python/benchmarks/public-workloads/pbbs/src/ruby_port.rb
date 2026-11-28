require 'numo/narray'
root=ENV.fetch('ALGORITHMS_ROOT')
src,ref,family,n,reps=ARGV
a=File.binread(src).unpack('Q<*');oracle=File.binread(ref).unpack('Q<*')
raise 'length' unless a.length==n.to_i && oracle.length==n.to_i
methods={}
Dir[File.join(root, 'sorting/*-sort/ruby')].sort.each do |dir|
  leaf=File.basename(File.dirname(dir))
  require File.join(dir,'lib',leaf.tr('-','_'))
  methods[leaf]=Object.const_get(leaf.split('-').map(&:capitalize).join).method(:sort!)
end
require File.join(root,'sorting/mean-width-pair-sort/ruby/lib/mean_width_pair_sort/native')
native=MeanWidthPairSort::Native.load(ENV.fetch('PBBS_MEAN_LIBRARY'))
methods['mean-width-native-binding']=native.method(:sort!)
methods['array-sort']=lambda { |xs| xs.sort!; 'builtin' }
methods['numo-array-roundtrip']=lambda { |xs| data=Numo::UInt64.cast(xs);data.inplace.sort;xs.replace(data.to_a);'native' }
prng=Random.new(20261128)
0.upto(reps.to_i) do |rep|
  methods.to_a.shuffle(random: prng).each_with_index do |(name,run),order|
    keys=a.map { |k| k }
    t=Process.clock_gettime(Process::CLOCK_MONOTONIC,:nanosecond)
    route=run.call(keys)
    ns=Process.clock_gettime(Process::CLOCK_MONOTONIC,:nanosecond)-t
    raise "#{name}: wrong output" unless keys==oracle
    puts ['ruby',family,n,rep,order,name,route,ns,'yes'].join(',')
  end
end
