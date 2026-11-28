require 'csv'
require 'digest'
require 'fiddle'
require_relative '../../lib/peak_pair_profile'
dir,library,dest,worker=ARGV
handle=Fiddle.dlopen(library)
fn=Fiddle::Function.new(handle['peak_challenge'],[Fiddle::TYPE_VOIDP,Fiddle::TYPE_SIZE_T,-Fiddle::TYPE_LONG_LONG,Fiddle::TYPE_INT,Fiddle::TYPE_VOIDP],Fiddle::TYPE_SIZE_T)
data=CSV.read(File.join(dir,'manifest.csv'),headers:true).select{|r| r['source']=='cluster' && r['w']=='5000000'}
ans=CSV.read(File.join(dir,'answers.csv'),headers:true).select{|r|r['source']=='cluster' && r['w']=='5000000'}.to_h{|r| [r['id'],r['profile']]}
rng=Random.new(1480+worker.to_i)
clock=-> {Process.clock_gettime(Process::CLOCK_MONOTONIC,:nanosecond)}
CSV.open(dest,'w') do |out|
  out<<%w[worker stage id sha256 method elapsed_ns calls profile]
  data.shuffle(random:rng).each do |r|
    raw=File.binread(File.join(dir,r['path']))
    raise unless Digest::SHA256.hexdigest(raw)==r['sha256']
    xs=raw.unpack('Q<*')
    w=r['w'].to_i
    %w[zjit-rank native-threshold native-static native-aligned].shuffle(random:rng).each do |name|
      index=%w[native-threshold native-static native-aligned].index(name)
      3.times do
        start=clock.call
        if index.nil?
          result=PeakPairProfile.profile(xs,w)
        else
          packed=xs.pack('Q*')
          result=Fiddle::Pointer.malloc(16*[xs.size+1,w].min,Fiddle::RUBY_FREE) do |output|
            used=fn.call(Fiddle::Pointer[packed],xs.size,w,index,output)
            output[0,16*used].unpack('Q*').each_slice(2).to_a
          end
        end
        t=clock.call-start
        value=result.map{|k,v|"#{k}:#{v}"}.join('|')
        raise unless value==ans.fetch(r['id'])
        out<<[worker,r['stage'],r['id'],r['sha256'],name,t,1,value]
      end
    end
  end
end
