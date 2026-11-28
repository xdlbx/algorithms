# frozen_string_literal: true
require 'csv'
require 'digest'
require 'fiddle'
require 'numo/narray'
require_relative '../../../ruby/lib/mean_width_pair_sort'
require_relative '../../../../exact-slot-sort/ruby/benchmarks/benchmark'
raise 'requires a little-endian host' unless [1].pack('Q') == [1].pack('Q<')
lib, manifest, output, public_library = ARGV
handle = Fiddle.dlopen(lib)
bridge = Fiddle::Function.new(handle['bench_sort_u64'], [Fiddle::TYPE_VOIDP, Fiddle::TYPE_SIZE_T, Fiddle::TYPE_INT], Fiddle::TYPE_INT)
routes = %w[trivial placed pairs collision_fallback std_sort]
clock = -> { Process.clock_gettime(Process::CLOCK_MONOTONIC, :nanosecond) }
ffi = lambda do |index, ordinary|
  lambda do |data|
    bytes = ordinary ? data.pack('Q*') : data
    start = clock.call
    code = bridge.call(bytes, bytes.bytesize / 8, index)
    duration = clock.call - start
    raise "native failure #{code}" if code < 0
    data.replace(bytes.unpack('Q*')) if ordinary
    [routes.fetch(code), duration]
  end
end
methods = {
  ['object','pure-port'] => ->(a) { [MeanWidthPairSort.sort!(a), nil] },
  ['object','array-sort'] => ->(a) { a.sort!; ['array_sort',nil] },
  ['object','ruby-tally'] => ->(a) { [tally_sort(a),nil] },
  ['object','numo-sort'] => ->(a) { x=Numo::UInt64.cast(a); x.inplace.sort; a.replace(x.to_a); ['numo',nil] },
  ['numo','numo-sort'] => ->(a) { a.inplace.sort; ['numo',nil] },
  ['bytes','numo-sort'] => lambda do |bytes|
    x=Numo::UInt64.from_binary(bytes)
    x.inplace.sort
    bytes.replace(x.to_binary)
    ['numo',nil]
  end
}
%w[object bytes].each do |contract|
  methods[[contract, 'ffi-mean-width']] = ffi.call(0,contract=='object')
  methods[[contract, 'ffi-std-sort']] = ffi.call(1,contract=='object')
end
if public_library
  require 'mean_width_pair_sort/native'
  public_sorter = MeanWidthPairSort::Native.load(public_library)
  methods.select! { |(contract,_),_| contract == 'object' }
  methods[['object','public-native']] = ->(a) { [public_sorter.sort!(a),nil] }
end
rng=Random.new(19368)
CSV.open(output,'w') do |out|
  out << %w[language family n rep sha256 contract method order elapsed_ns abi_ns route verified]
  groups=CSV.read(manifest,headers:true).group_by { |r| r['rep'].to_i }.sort
  groups.each do |rep, rows|
    rows.shuffle(random:rng).each do |r|
      raw=File.binread(File.join(File.dirname(manifest),r['path']))
      n=r['n'].to_i
      raise 'input hash or count mismatch' unless raw.bytesize==n*8 && Digest::SHA256.hexdigest(raw)==r['sha256']
      source=raw.unpack('Q*')
      expected=source.sort
      base=Numo::UInt64.cast(source)
      selected=[]
      methods.to_a.shuffle(random:rng).each_with_index do |((contract,name),run),order|
        data=case contract
             when 'object' then source.map { |v| v }
             when 'bytes' then String.new(capacity:raw.bytesize,encoding:Encoding::BINARY) << raw
             when 'numo' then base.dup
             end
        started=clock.call
        route, abi=run.call(data)
        elapsed=clock.call-started
        actual=case contract
               when 'object' then data
               when 'bytes' then data.unpack('Q*')
               when 'numo' then data.to_a
               end
        raise "#{contract} #{name} on #{r['path']}" unless actual==expected
        selected << route if ['ffi-mean-width','pure-port','public-native'].include?(name)
        out << ['ruby',r['family'],n,rep,r['sha256'],contract,name,order,elapsed,abi,route,'yes'] unless rep.zero?
      end
      raise "route mismatch #{selected}" unless selected.uniq.length==1
    end
    out.flush
  end
end
