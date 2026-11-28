# frozen_string_literal: true
require_relative '../lib/rank_raster_profile'
require_relative '../../../peak-pair-profile/ruby/lib/peak_pair_profile'
require_relative '../../../peak-pair-profile/ruby/benchmarks/folded_scan'
require_relative '../../../peak-pair-profile/ruby/benchmarks/controls'
module RasterBindingControls
  module_function
  def dense(xs,w)
    n=xs.length
    return [[n,w]] if n<2 || xs[0]==xs[-1]
    base=xs[0];size=xs[-1]-base+1
    return ProfileControls.sweep(xs,w) if w>65536 || size>[4<<20,16*n+1].min
    length=((size+w-1)/w+2)*w
    counts=Array.new(length,0)
    xs.each { |x| counts[x-base+w+1]+=1 }
    carry=i=0
    while i<length
      carry+=counts[i];counts[i]=carry;i+=1
    end
    peaks=Array.new(w,0)
    start=0
    while start<length-w
      p=0
      while p<w
        load=counts[start+w+p]-counts[start+p]
        peaks[p]=load if load>peaks[p]
        p+=1
      end
      start+=w
    end
    peaks.tally.sort
  end

  def methods(library,ffi)
    pure={'pure-rank'=>RankRasterProfile.method(:profile),'pure-histogram'=>method(:dense),
          'peak-pair'=>PeakPairProfile.method(:profile),'folded-scan'=>FoldedScan.method(:profile),
          'residue-sweep'=>ProfileControls.method(:sweep)}
    methods=pure.to_h { |name,f| [name,->(x,w){ f.call(x.is_a?(String) ? x.unpack('Q*') : x,w) }] }
    if ffi
      api=RankRasterProfile::Native.new(library)
      methods['native-rank']=api.method(:profile)
      %w[hist bank4 bank8 merge chronological shared4 shared8 shared16].each_with_index do |name,i|
        methods['native-'+name]=->(x,w){ api.send(:control,i+1,x,w) }
      end
    end
    methods
  end
end
