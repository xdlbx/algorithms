# frozen_string_literal: true
require 'csv'
require 'digest'
require 'numo/narray'
require_relative 'support'

def prescan(data)
  i = 1
  i += 1 while i < data.length && data[i - 1] <= data[i]
  return 'already_sorted' if i == data.length
  data.sort!
  'native_fallback'
end

# A histogram using Ruby's native tally and range fill. Sorts only distinct keys.
def tally_sort(data)
  counts = data.tally
  at = 0
  counts.keys.sort.each do |key|
    count = counts[key]
    data.fill(key, at, count)
    at += count
  end
  'histogram'
end

def benchmark(manifest, output)
  rows = CSV.read(manifest, headers: true)
  methods = SORTERS.to_h { |name, sorter| [name, [false, sorter.method(:sort!)]] }
  methods['ruby-array-sort'] = [false, ->(a) { a.sort!; 'native' }]
  methods['ruby-prescan-array-sort'] = [false, method(:prescan)]
  methods['ruby-tally-sort'] = [false, method(:tally_sort)]
  methods['numo-uint64-narray-native'] = [true, ->(a) { a.inplace.sort; 'native' }]
  methods['numo-uint64-array-roundtrip'] = [false, lambda do |a|
    typed = Numo::UInt64.cast(a)
    typed.inplace.sort
    a.replace(typed.to_a)
    'native'
  end]
  rng = Random.new(0xC1AB5)
  CSV.open(output, 'w') do |out|
    out << %w[language family n rep method elapsed_ns route verified method_order]
    rows.group_by { |r| r['rep'].to_i }.sort.each do |rep, blocks|
      blocks.shuffle(random: rng).each do |block|
        raw = File.binread(File.join(File.dirname(manifest), block['path']))
        n = block['n'].to_i
        if raw.bytesize != n*8 || Digest::SHA256.hexdigest(raw) != block['sha256']
          raise "bad fixture #{block['path']}"
        end
        source = raw.unpack('Q<*')
        base = Numo::UInt64.cast(source)
        expected = source.sort
        methods.to_a.shuffle(random: rng).each_with_index do |(name, (native, run)), pos|
          # Array#dup can share storage until mutation. Materialize unshared
          # input so an incidental copy-on-write cost does not favor a method.
          data = native ? base.dup : source.map { |key| key }
          start = Process.clock_gettime(Process::CLOCK_MONOTONIC, :nanosecond)
          route = run.call(data)
          elapsed = Process.clock_gettime(Process::CLOCK_MONOTONIC, :nanosecond) - start
          actual = native ? data.to_a : data
          raise "mismatch #{name} on #{block['path']}" unless actual == expected
          out << ['ruby', block['family'], n, rep, name, elapsed, route, 'yes', pos] unless rep.zero?
        end
      end
      out.flush
    end
  end
end

if $PROGRAM_NAME == __FILE__
  manifest = ARGV.fetch(0, File.expand_path('../../python/benchmarks/fixtures/generated/manifest.csv', __dir__))
  output = ARGV.fetch(1, File.join(__dir__, 'timings.csv'))
  benchmark(manifest, output)
end
