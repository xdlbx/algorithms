# frozen_string_literal: true
require_relative 'counter'
require_relative 'baselines'
methods = [PhaseWindowCounter.method(:count), PhaseBaselines.method(:event_sweep),
           PhaseBaselines.method(:dense_difference), PhaseBaselines.method(:bitset)]
checked = 0
check = lambda do |keys,w,c|
  expected = PhaseBaselines.direct(keys,w,c)
  actual = methods.map { |fn| fn.call(keys,w,c) }
  raise "mismatch #{keys.inspect} #{w} #{c} #{actual}" unless actual.all? { |v| v == expected }
  checked += 1
end
(0..6).each do |n|
  (0...6).to_a.repeated_combination(n) do |keys|
    (1..8).each { |w| (1..3).each { |c| check.call(keys,w,c) } }
  end
end
rng = Random.new(914)
top = (1 << 64)-1
350.times do
  w = rng.rand(1...128)
  n = rng.rand(0...100)
  c = rng.rand(1...9)
  keys = Array.new(n) { rng.rand(1...300) }.sort
  check.call(keys,w,c)
  check.call(keys.map { |x| top-300+x },w,c)
end
extremes = [[[],top,1,top],[[0,top],top,1,top],[[0,1],top,1,1],
            [[top-1,top],top,1,1],[[0,top-1],top,1,top-1],
            [[top,top],top,1,0],[[0,top,top],top,2,top]]
extremes.each do |keys,w,c,expected|
  unless PhaseWindowCounter.count(keys,w,c) == expected && PhaseBaselines.event_sweep(keys,w,c) == expected
    raise 'uint64 extreme mismatch'
  end
end
[[0,1],[top+1,1],[1,0]].each do |w,c|
  begin
    PhaseWindowCounter.count([],w,c)
  rescue ArgumentError
    next
  end
  raise 'invalid parameter accepted'
end
puts "#{checked} direct-binning cases, #{extremes.size} uint64-width extremes, 3 invalid parameters"
