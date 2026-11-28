# frozen_string_literal: true

entry_wall_ns = Process.clock_gettime(Process::CLOCK_REALTIME, :nanosecond)
clock = -> { Process.clock_gettime(Process::CLOCK_MONOTONIC, :nanosecond) }
entry_ns = clock.call
require 'csv'
require 'digest'
require 'json'
require_relative 'panel'

dir, launched = ARGV
job = JSON.parse(File.read(File.join(dir, 'job.json')))
mode = job.fetch('mode')
jit_state = [RubyVM::YJIT.enabled?, RubyVM::ZJIT.enabled?]
expected_state = { 'interpreter' => [false, false], 'yjit' => [true, false], 'zjit' => [false, true] }
raise 'Unexpected Ruby engine or JIT flags' unless RUBY_ENGINE == 'ruby' && jit_state == expected_state.fetch(mode)
lib = job.fetch('library')
panel = PackedStudy.methods(lib)
raise 'Wrong method inventory' unless panel.keys.sort == job.fetch('methods').sort

def compiled_sequences
  (RubyVM::YJIT.runtime_stats || RubyVM::ZJIT.stats || {}).fetch(:compiled_iseq_count, 0)
end

ready_ns = clock.call
initial_iseqs = compiled_sequences
[[384, 12], [4096, 4], [32_768, 1]].each do |count, repeats|
  values = Array.new(count) { |i| i * 3 / 8 + i / 123 }.freeze
  bytes = values.pack('Q*').freeze
  want = panel.fetch('pure-histogram').call(values, 60)
  panel.each_value do |function|
    repeats.times do
      raise 'Wrong synthetic profile' unless function.call(bytes, 60) == want && function.call(values, 60) == want
    end
  end
end
warm_ns = clock.call
warm_iseqs = compiled_sequences
cases = job.fetch('cases').transform_values do |row|
  raw = File.binread(File.join(job.fetch('fixtures'), row.fetch('path')))
  raise 'Wrong fixture digest' unless Digest::SHA256.hexdigest(raw) == row.fetch('sha256')
  ticks = raw.unpack('Q<*').freeze
  raise 'Wrong fixture size or order' unless ticks.size == 32_768 && ticks.each_cons(2).all? { |a, b| a <= b }
  want = row.fetch('profile').split('|').map { |s| s.split(':').map { |n| Integer(n) } }
  raise 'Invalid phase histogram' unless want.sum(&:last) == 60 && want.all? { |_, mass| mass.positive? }
  { 'packed' => ticks.pack('Q*').freeze, 'ordinary' => ticks, 'expected' => want,
    'profile' => row.fetch('profile'), 'sha256' => row.fetch('sha256') }
end
setup_ns = clock.call
minimum, maximum, target = job.values_at('min_calls', 'max_calls', 'target_ns')
CSV.open(File.join(dir, 'raw.csv'), 'wb', row_sep: "\n") do |out|
  out << %w[mode worker stage position round date representation method n width input_sha256 calls elapsed_ns profile]
  job.fetch('schedule').each_with_index do |(round, date, rep, method), index|
    sample = cases.fetch(date)
    ticks = sample.fetch(rep)
    expected = sample.fetch('expected')
    function = panel.fetch(method)
    elapsed = calls = 0
    while calls < minimum || (elapsed < target && calls < maximum)
      before = clock.call
      actual = function.call(ticks, 60)
      duration = clock.call - before
      raise "Incorrect profile or clock for #{date} #{method}" unless duration.positive? && actual == expected
      elapsed += duration
      calls += 1
    end
    out << [mode, job.fetch('worker'), job.fetch('stage'), index, round, date, rep, method, 32_768, 60,
            sample.fetch('sha256'), calls, elapsed, sample.fetch('profile')]
  end
end
receipt = job.fetch('host').merge(
  'mode' => mode, 'worker' => job.fetch('worker'), 'stage' => job.fetch('stage'),
  'runtime' => RUBY_DESCRIPTION, 'fiddle' => Fiddle::VERSION, 'yjit' => jit_state[0], 'zjit' => jit_state[1],
  'clock_resolution_ns' => Process.clock_getres(Process::CLOCK_MONOTONIC, :nanosecond),
  'startup_wall_ns' => entry_wall_ns - Integer(launched), 'imports_and_library_ns' => ready_ns - entry_ns,
  'synthetic_warmup_ns' => warm_ns - ready_ns, 'fixture_setup_ns' => setup_ns - warm_ns,
  'compiled_iseqs_at_entry' => initial_iseqs, 'compiled_iseqs_after_warmup' => warm_iseqs,
  'compiled_iseqs_at_exit' => compiled_sequences, 'library_sha256' => Digest::SHA256.file(lib).hexdigest,
  'extension_sha256' => Digest::SHA256.file(ENV.fetch('RANK_RUBY_EXTENSION')).hexdigest
)
File.write(File.join(dir, 'receipt.json'), JSON.pretty_generate(receipt) + "\n")
