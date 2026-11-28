# frozen_string_literal: true
require 'csv'
require 'digest'
require_relative 'cadence_controls'
mode,worker,schedule,fixtures,output = ARGV
raise 'wrong runtime' if mode == 'jruby' && RUBY_ENGINE != 'jruby'
raise 'YJIT disabled' if mode == 'yjit' && !RubyVM::YJIT.enabled?
raise 'ZJIT disabled' if mode == 'zjit' && !RubyVM::ZJIT.enabled?
raise 'plain Ruby uses a JIT' if mode == 'cruby' && (RubyVM::YJIT.enabled? || (defined?(RubyVM::ZJIT) && RubyVM::ZJIT.enabled?))
examples=[[(0...80).map {|i| 11*i},7,1,7],[[0,1,7],7,1,0],[[5,9],7,1,4],[[1,3,10,11],6,2,6]]
180.times do
  CadenceControls::METHODS.each_value do |fn|
    examples.each { |xs,w,c,want| raise 'warmup failed' unless fn.call(xs,w,c) == want }
  end
end
cols=%w[source stage id n w c]
CSV.open(output,'w') do |wr|
  wr << ['mode','worker',*cols,'method','order','elapsed_ns','calls','result']
  CSV.foreach(schedule,headers:true) do |r|
    raw=File.binread(File.join(fixtures,r['path']))
    raise 'hash' unless Digest::SHA256.hexdigest(raw)==r['sha256']
    xs=raw.unpack('Q<*')
    n,w,c,expected=r.values_at('n','w','c','expected').map(&:to_i)
    raise 'input length' unless xs.length==n
    r['methods'].split('|').each_with_index do |name,order|
      fn=CadenceControls::METHODS.fetch(name)
      raise [r,name].inspect unless fn.call(xs,w,c)==expected
      total=calls=0
      chunk=1
      loop do
        start=Process.clock_gettime(Process::CLOCK_MONOTONIC,:nanosecond)
        chunk.times { raise name unless fn.call(xs,w,c)==expected }
        total += [1,Process.clock_gettime(Process::CLOCK_MONOTONIC,:nanosecond)-start].max
        calls += chunk
        break if total>=250_000 || calls>=4096
        chunk=[4096-calls,[1,(500_000-total)*calls/total].max].min
      end
      wr << [mode,worker,*r.values_at(*cols),name,order,total,calls,expected]
    end
    wr.flush
  end
end
