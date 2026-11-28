# frozen_string_literal: true

require 'csv'
require 'digest'
require_relative 'controls'

fixtures, output, worker, mode, short = ARGV
worker = Integer(worker)
rng = Random.new(94210 + worker)
rows = CSV.read(File.join(fixtures, 'manifest.csv'), headers: true)
key = ->(r) { r.values_at('source', 'stage', 'id', 'w') }
answers = CSV.read(File.join(fixtures, 'answers.csv'), headers: true).to_h { |r| [key.call(r), r['profile']] }
rows = rows.to_a.drop(1).map { |v| rows.headers.zip(v).to_h } if rows.is_a?(CSV::Table)
if short == 'short'
  first = {}
  rows.each { |r| first[[r['source'], r['stage']]] ||= r['id'] }
  rows.select! { |r| r['id'] == first[[r['source'], r['stage']]] }
end
clock = -> { Process.clock_gettime(Process::CLOCK_MONOTONIC, :nanosecond) }
encode = ->(pairs) { pairs.map { |k, v| "#{k}:#{v}" }.join('|') }
panel = {'rank-pair' => PeakPairProfile.method(:profile), 'event-sweep' => ProfileControls.method(:sweep),
         'bin-pair' => ProfileControls.method(:aligned), 'all-pairs' => ->(x,w) { ProfileControls.aligned(x,w,false) },
         'folded-scan' => FoldedScan.method(:profile)}
CSV.open(output, 'w') do |csv|
  csv << %w[mode worker source stage id n w sha256 method batch elapsed_ns calls profile]
  rows.shuffle(random: rng).each do |r|
    data = File.binread(File.join(fixtures, r['path']))
    raise 'fixture checksum' unless Digest::SHA256.hexdigest(data) == r['sha256']
    xs = data.unpack('Q<*')
    width = r['w'].to_i
    expected = answers.fetch(key.call(r))
    prefix = [mode, worker, *r.values_at('source','stage','id','n','w','sha256')]
    panel.to_a.shuffle(random: rng).each do |name, f|
      start = clock.call
      raise "oracle #{name}" unless encode.call(f.call(xs,width)) == expected
      estimate = [1, clock.call-start].max
      calls = [32, [1, (1_000_000+estimate-1)/estimate].max].min
      3.times do |batch|
        result = nil
        start = clock.call
        calls.times { result = f.call(xs,width) }
        elapsed = clock.call-start
        result = encode.call(result)
        raise "timed result #{name}" unless result == expected
        csv << [*prefix,name,batch,elapsed,calls,result]
      end
    end
    csv.flush
  end
end
