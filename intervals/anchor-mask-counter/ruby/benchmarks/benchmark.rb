# frozen_string_literal: true

require 'csv'
require 'digest'
require_relative '../lib/anchor_mask_counter'
require_relative '../../../phase-window-counter/ruby/lib/phase_window_counter'
require_relative '../../../phase-window-counter/ruby/baselines'
require_relative 'projected'

def scalar(keys, w, c)
  Projected.dispatch(keys, w, c) { |data, width, cap, anchor, length| scalar_anchored(data, width, cap, anchor, length) }
end

def scalar_anchored(keys, w, c, anchor, length)
  limit = keys.length - c
  valid = 0
  length.times do |j|
    phase = (anchor + j) % w
    i = 0
    while i < limit
      x = keys[i]
      gap = keys[i+c] - x
      if gap < w
        r = x % w
        distance = phase > r ? phase-r : w-(r-phase)
        break if distance > gap
      end
      i += 1
    end
    valid += 1 if i == limit
  end
  valid
end

methods = {'anchor-mask' => AnchorMaskCounter.method(:count), 'phase-window' => PhaseWindowCounter.method(:count),
           'anchor-scalar' => method(:scalar), 'anchor-difference' => Projected.method(:count),
           'endpoint-sweep' => PhaseBaselines.method(:event_sweep), 'dense-difference' => PhaseBaselines.method(:dense_difference),
           'bitset' => PhaseBaselines.method(:bitset), 'direct' => PhaseBaselines.method(:direct)}
batches = {}
directory, output = ARGV
CSV.open(output, 'w') do |results|
  results << %w[language family n w c rep method order elapsed_ns calls result]
  CSV.foreach(File.join(directory, 'schedule.csv'), headers: true) do |row|
    n, w, c, rep, expected = row.values_at('n', 'w', 'c', 'rep', 'expected').map(&:to_i)
    raw = File.binread(File.join(directory, row['path']))
    raise row['path'] unless Digest::SHA256.hexdigest(raw) == row['sha256']
    keys = raw.unpack('Q<*')
    raise 'wrong n' unless keys.length == n
    row['methods'].split('|').each_with_index do |method, order|
      key = [row['family'], n, method]
      fn = methods.fetch(method)
      chunk = rep.zero? ? 1 : batches.fetch(key)
      calls = elapsed = 0
      result = nil
      loop do
        start = Process.clock_gettime(Process::CLOCK_MONOTONIC, :nanosecond)
        chunk.times do
          result = fn.call(keys, w, c)
          raise [key, expected, result].inspect unless result == expected
        end
        elapsed += [1, Process.clock_gettime(Process::CLOCK_MONOTONIC, :nanosecond)-start].max
        calls += chunk
        break if rep.zero? || elapsed >= 250000 || calls == 4096

        chunk = [4096-calls, ((500000-elapsed)*calls+elapsed-1)/elapsed].min
      end
      batches[key] = [4096, (500000 + elapsed-1)/elapsed].min if rep.zero?
      results << ['Ruby', row['family'], n, w, c, rep, method, order, elapsed, calls, result]
    end
    results.flush
  end
end
