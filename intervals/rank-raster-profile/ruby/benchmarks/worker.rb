# frozen_string_literal: true
require 'csv'
require 'digest'
require_relative 'controls'
mode,worker,library,fixtures,schedule,output=ARGV
raise 'wrong runtime' if mode=='jruby' && RUBY_ENGINE!='jruby'
raise 'YJIT disabled' if mode=='yjit' && !RubyVM::YJIT.enabled?
raise 'ZJIT disabled' if mode=='zjit' && !RubyVM::ZJIT.enabled?
raise 'unexpected JIT' if mode=='cruby' && (RubyVM::YJIT.enabled? || (defined?(RubyVM::ZJIT) && RubyVM::ZJIT.enabled?))
panel=RasterBindingControls.methods(library,true)
xs=(0...384).map {|i| (i/3)*4+(i%3)/2}
[5,37,128].each do |w|
  panel.each do |name,fn|
    18.times { raise "warmup #{name}" unless fn.call(xs,w)==fn.call(xs.pack('Q*').freeze,w) }
  end
end
fields=%w[source stage id n w sha256 representation batch]
CSV.open(output,'w') do |out|
  out << ['mode','worker',*fields,'method','order','elapsed_ns','calls','profile']
  CSV.foreach(schedule,headers:true) do |row|
    raw=File.binread(File.join(fixtures,row['path']))
    raise 'hash' unless Digest::SHA256.hexdigest(raw)==row['sha256']
    n,w=row.values_at('n','w').map(&:to_i)
    xs=raw.unpack('Q<*')
    raise 'length' unless xs.length==n
    tick=row['representation']=='ordinary' ? xs : xs.pack('Q*').freeze
    want=row['expected'].split('|').map {|p| p.split(':').map(&:to_i)}
    row['methods'].split('|').each_with_index do |name,order|
      fn=panel.fetch(name)
      start=Process.clock_gettime(Process::CLOCK_MONOTONIC,:nanosecond)
      result=fn.call(tick,w)
      elapsed=[1,Process.clock_gettime(Process::CLOCK_MONOTONIC,:nanosecond)-start].max;calls=1
      raise [row['id'],w,name,result,want].inspect unless result==want
      if elapsed<40_000
        while calls<128 && elapsed<150_000
          num=[128-calls,[1,(200_000-elapsed)*calls/elapsed].max].min
          start=Process.clock_gettime(Process::CLOCK_MONOTONIC,:nanosecond)
          num.times {result=fn.call(tick,w)}
          elapsed+=[1,Process.clock_gettime(Process::CLOCK_MONOTONIC,:nanosecond)-start].max;calls+=num
          raise name unless result==want
        end
      end
      out << [mode,worker,*row.values_at(*fields),name,order,elapsed,calls,result.map{|p|p.join(':')}.join('|')]
    end
    out.flush
  end
end
