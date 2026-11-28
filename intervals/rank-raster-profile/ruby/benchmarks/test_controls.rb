require_relative 'controls'
panel=RasterBindingControls.methods(File.expand_path(ARGV.fetch(0)),true)
cases=(0..5).flat_map{ |n| (0...5).to_a.repeated_combination(n).flat_map{|x|[1,2,5,8].map{|w|[x,w]}}}
rng=Random.new(882002)
600.times do
  base=[0,2**63,2**64-1001].sample(random:rng)
  cases << [Array.new(rng.rand(40)){base+rng.rand(1000)}.sort,[1,63,64,65,65537,2**64-1].sample(random:rng)]
end
cases.each do |xs,w|
  hist=Hash.new(0); cuts=([0,w]+xs.map{|v|v%w+1}).uniq.sort
  cuts.each_cons(2){|a,b| top=xs.map{|x|(x-a).div(w)}.tally.values.max||0;hist[top]+=b-a}
  [xs,xs.pack('Q*').freeze].each do |rep|
    panel.each do |name,fn|
      got=fn.call(rep,w);raise [name,xs,w,got,hist.sort].inspect unless got==hist.sort
    end
  end
end
puts "#{cases.size} synthetic queries, both representations, #{panel.size} methods passed"
