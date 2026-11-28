# frozen_string_literal: true
require_relative 'support'

def route_oracle(slug, data)
  n = data.length
  return 'trivial' if n < 2
  lo, hi = data.minmax
  width = 1
  if slug == 'spacing-pair-sort'
    width *= 2 while 2 * width <= (hi - lo) / n + 1
  else
    width *= 2 while width <= (hi - lo) / n
  end
  counts = if slug == 'mean-width-pair-sort'
             exact_width = (hi - lo) / n + 1
             data.map { |x| (x - lo) / exact_width }.tally
           else
             data.map { |x| x / width }.tally
           end
  if %w[dyadic-pair-buckets spacing-pair-sort mean-width-pair-sort].include?(slug)
    return {1 => 'placed', 2 => 'pairs'}.fetch(counts.values.max, 'collision_fallback')
  end
  return 'range_fallback' if hi / width - lo / width != n - 1
  excess = n - counts.size
  return 'placed' if excess.zero?
  return 'repaired' if excess == 1 && slug == 'dyadic-one-spill'
  'collision_fallback'
end

def check_one(slug)
  sorter = SORTERS.fetch(slug)
  count = 0
  observed = {}
  check = lambda do |source|
    data = source.dup
    alias_ref = data
    result = sorter.sort!(data)
    expected = route_oracle(slug, source)
    unless data.equal?(alias_ref) && data == source.sort && result == expected
      raise "mismatch #{slug} #{source.inspect} #{result} #{expected}"
    end
    observed[result] = true
    count += 1
    result
  end
  (0..6).each { |n| [0, 1, 3, 5, 8].repeated_permutation(n, &check) }
  high = (1 << 64) - 1
  [[high], [high, 0], [high, high], [0, high, 1 << 63, high-1], [8, 8, 0, 24],
   [0, 16, 16, 24], [0, 0, 16, 24], [0, 8, 24, 24], [0, 8, 8, 8, 32],
   [0, 8, 9, 10, 24, 40, 41, 56]].each(&check)
  rng = Random.new(612)
  300.times do
    n = rng.rand(2...120)
    check.call(Array.new(n) { rng.rand(1 << 64) })
    check.call(Array.new(n) { high - rng.rand(3*n) })
  end
  [1, 3, 5, 7, 8, 17, 33, 251, 65537].each do |spacing|
    [3, 19, 511].each do |n|
      offset = (1 << 60) + rng.rand(spacing)
      data = Array.new(n) { |i| offset + i*spacing + rng.rand(spacing) }.shuffle(random: rng)
      route = check.call(data)
      if %w[spacing-pair-sort mean-width-pair-sort].include?(slug) && !%w[placed pairs].include?(route)
        raise "unexpected fallback at spacing #{spacing}"
      end
    end
  end
  wanted = %w[trivial placed collision_fallback]
  wanted << (%w[dyadic-pair-buckets spacing-pair-sort mean-width-pair-sort].include?(slug) ? 'pairs' : 'range_fallback')
  wanted << 'repaired' if slug == 'dyadic-one-spill'
  raise "missing route #{slug}" unless wanted.sort == observed.keys.sort
  puts "#{slug}: #{count} Ruby inputs, all routes passed"
end

SORTERS.each_key { |slug| check_one(slug) } if $PROGRAM_NAME == __FILE__
