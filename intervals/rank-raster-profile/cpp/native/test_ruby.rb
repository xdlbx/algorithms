require 'rank_raster_profile'
native = RankRasterProfile::Native.new(ARGV[-1])
[[0,0,1,3], [0,0,1,3].pack('Q*')].each do |xs|
  raise unless native.profile(xs, 3) == [[2,1],[3,2]]
end
raise unless native.profile([2**64-2,2**64-1],2**64-1) == [[1,1],[2,2**64-2]]
