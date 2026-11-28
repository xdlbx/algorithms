# frozen_string_literal: true
require 'csv'
require 'digest'
repo, manifest, candidate, control, output = ARGV
require File.join(repo, 'sorting/exact-slot-sort/ruby/benchmarks/support')
require File.join(repo, 'sorting/mean-width-pair-sort/ruby/lib/mean_width_pair_sort/native')
methods = SORTERS.transform_values { |sorter| sorter.method(:sort!) }
methods['ruby-array-sort'] = ->(keys) { keys.sort!; 'native' }
methods['public-native'] = MeanWidthPairSort::Native.load(candidate).method(:sort!)
methods['same-loader-std-sort'] = MeanWidthPairSort::Native.load(control).method(:sort!)
rng = Random.new(22031)
CSV.open(output, 'w') do |out|
  out << %w[language family n rep method elapsed_ns route verified method_order]
  CSV.read(manifest, headers: true).group_by { |r| r['rep'].to_i }.sort.each do |rep, block|
    block.shuffle(random: rng).each do |r|
      bytes = File.binread(File.join(File.dirname(manifest), r['path']))
      raise 'unexpected fixture' unless bytes.bytesize == 8*r['n'].to_i && Digest::SHA256.hexdigest(bytes) == r['sha256']
      source = bytes.unpack('Q<*')
      expected = source.sort
      methods.to_a.shuffle(random: rng).each_with_index do |(name, fn), index|
        keys = source.map { |key| key }
        t = Process.clock_gettime(Process::CLOCK_MONOTONIC, :nanosecond)
        route = fn.call(keys)
        dt = Process.clock_gettime(Process::CLOCK_MONOTONIC, :nanosecond) - t
        raise "#{name} output mismatch" unless keys == expected
        out << ['ruby',r['family'],r['n'],rep,name,dt,route,'yes',index] if rep.positive?
      end
    end
  end
end
