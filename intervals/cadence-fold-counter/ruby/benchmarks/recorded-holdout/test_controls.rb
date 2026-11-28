require_relative 'cadence_controls'
def check(xs,w,c)
  cuts=([0,w]+xs.map {|v| v%w+1}).uniq.sort
  want=cuts.each_cons(2).sum do |a,b|
    groups=xs.group_by {|v| (v-a).div(w)}
    groups.values.all? {|g| g.length<=c} ? b-a : 0
  end
  CadenceControls::METHODS.each do |name,f|
    next if w>4096 && %w[dense-difference bitset direct].include?(name)
    got=f.call(xs,w,c)
    raise [name,xs,w,c,got,want].inspect unless got==want
  end
end
nchecks=0
(0..5).each do |n|
  (0..4).to_a.repeated_combination(n) do |xs|
    (1..7).each { |w| (1..3).each { |c| check(xs,w,c); nchecks+=1 } }
  end
end
rng=Random.new(20261127)
500.times do
  xs=Array.new(rng.rand(15)) { [0,1,2**63,2**64-1,rng.rand(2**64)].sample(random:rng) }.sort
  check(xs,[4097,65537,2**63+1,2**64-1].sample(random:rng),rng.rand(1..6));nchecks+=1
end
puts "#{nchecks} occupancy-oracle cases passed for eligible controls"
