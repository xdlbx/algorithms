# frozen_string_literal: true
require 'csv'
require 'digest'
require_relative 'counter'
require_relative 'baselines'

def catalogue(n,w,c)
  methods = {
    'phase-window-counter' => PhaseWindowCounter.method(:count),
    'full-event-sweep' => PhaseBaselines.method(:event_sweep)
  }
  methods['dense-difference'] = PhaseBaselines.method(:dense_difference) if w <= 262144
  methods['integer-bitset'] = PhaseBaselines.method(:bitset) if w <= 262144 && w*[1,n-c].max <= (1 << 31)
  methods['direct-binning'] = PhaseBaselines.method(:direct) if w <= 16384 && w*[1,n].max <= 4000000
  methods
end

manifest = ARGV.fetch(0, File.expand_path('../python/benchmarks/fixtures/generated/manifest.csv', __dir__))
output = ARGV.fetch(1, File.join(__dir__, 'timings.csv'))
rows = CSV.read(manifest, headers: true)
rng = Random.new(43135)
CSV.open(output, 'w') do |out|
  out << %w[language family n w c rep method elapsed_ns route verified method_order result]
  rows.group_by { |r| r['rep'].to_i }.sort.each do |rep, blocks|
    blocks.shuffle(random: rng).each do |row|
      n,w,c = %w[n w c].map { |key| row[key].to_i }
      raw = File.binread(File.join(File.dirname(manifest),row['path']))
      raise 'bad fixture' unless raw.bytesize == 8*n && Digest::SHA256.hexdigest(raw) == row['sha256']
      keys = raw.unpack('Q<*').freeze
      raise 'unsorted keys' unless keys.each_cons(2).all? { |x,y| x <= y }
      expected = PhaseBaselines.event_sweep(keys,w,c)
      catalogue(n,w,c).to_a.shuffle(random: rng).each_with_index do |(name,fn),pos|
        start = Process.clock_gettime(Process::CLOCK_MONOTONIC, :nanosecond)
        result = fn.call(keys,w,c)
        elapsed = Process.clock_gettime(Process::CLOCK_MONOTONIC, :nanosecond)-start
        raise "mismatch #{name} #{row['path']}" unless result == expected
        out << ['ruby',row['family'],n,w,c,rep,name,elapsed,'count','yes',pos,result] unless rep.zero?
      end
    end
    out.flush
  end
end
