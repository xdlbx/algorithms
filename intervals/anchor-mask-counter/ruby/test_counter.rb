# frozen_string_literal: true
require_relative 'lib/anchor_mask_counter'

def occupancy(keys, w, c)
  events = ([0, w] + keys.map { |x| x%w + 1 }).uniq.sort
  events.each_cons(2).sum do |phase, stop|
    sizes = Hash.new(0)
    keys.each { |x| sizes[(x-phase).div(w)] += 1 }
    sizes.values.all? { |size| size <= c } ? stop-phase : 0
  end
end

max = (1 << 64)-1
widths = [1, 2, 63, 64, 65, 66, 127, 257, (1 << 63)-1, 1 << 63, max-1, max]
checked = 0
check = lambda do |keys, w, c|
  got = AnchorMaskCounter.count(keys.freeze,w,c)
  raise "occupancy mismatch: #{keys}, #{w}, #{c}" unless got == occupancy(keys,w,c)
  checked += 1
end
256.times do |mask|
  keys = Array.new(4) { |j| (mask >> (2*j)) & 3 }.sort
  (1..10).each { |w| (1..4).each { |c| check.call(keys,w,c) } }
end
widths.each do |w|
  180.times do |i|
    base = [0, (1 << 63)-500, max-2048][i % 3]
    keys = Array.new(i % 13) { |j| base+(j*j*73+i*j*31+i)%1500 }.sort
    check.call(keys,w,1+i%5)
  end
  [0, 1, 63, 64, 65].each do |g|
    [1,2].each do |c|
      check.call([max-g,max],w,c)
      check.call([81,150,150+g,345,540],w,c)
      check.call([0,0,g,1 << 63,max],w,c)
    end
  end
end
[[0,1],[1,0]].each do |w,c|
  begin
    AnchorMaskCounter.count([], w, c)
  rescue ArgumentError
    next
  end
  raise 'invalid parameter was accepted'
end
puts "#{checked} occupancy comparisons passed"
