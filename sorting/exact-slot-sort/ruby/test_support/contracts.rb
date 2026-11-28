# frozen_string_literal: true

# Framework-independent contract cases. The framework adapters provide equal, same and raises.
module PortContracts
  MAX = 2**64-1
  module_function

  def sort_invariants(api, sample, check)
    keys = sample.dup
    alias_array = keys
    expected = sample.sort
    route = api.sort!(keys)
    check.same(alias_array, keys)
    check.equal_value(expected, alias_array)
    route
  end

  def sorting(slug, api)
    pair = %w[twin-bucket-sort any-spacing-pair-sort mean-width-pair-sort].include?(slug)
    clustered_route = pair ? 'pairs' : (slug == 'one-spill-sort' ? 'repaired' : 'collision_fallback')
    {
      'sorts unsigned extremes and preserves duplicates in the caller array' => lambda do |check|
        [[], [MAX], [MAX,0,2**63,0,MAX], [9,7,5,3], [1,1,2,2]].each do |sample|
          sort_invariants(api, sample, check)
        end
      end,
      'reports placement, local collision handling and the documented fallback' => lambda do |check|
        cases = [[[], 'trivial'], [[MAX], 'trivial'], [[12,0,8,4], 'placed'],
                 [[1,0,8,12], clustered_route], [[9,8,0,12], clustered_route],
                 [[0,0,0,12], 'collision_fallback'], [[7,7,7,7], pair ? 'collision_fallback' : 'range_fallback']]
        cases.each { |values, route| check.equal_value(route, sort_invariants(api, values, check)) }
      end,
      'agrees with Array sort on every length-four word over a three-key alphabet' => lambda do |check|
        [0, 9, MAX].repeated_permutation(4) { |sample| sort_invariants(api, sample, check) }
      end,
      'agrees with Array sort on deterministic irregular, jittered and ordered inputs' => lambda do |check|
        rng = Random.new(36301)
        120.times do |i|
          n = 2 + i % 35
          sample = case i % 4
                   when 0 then Array.new(n) { rng.rand(0..MAX) }
                   when 1 then Array.new(n) { |j| 7*j+rng.rand(7) }.shuffle(random: rng)
                   when 2 then Array.new(n) { rng.rand(8) }.sort.reverse
                   else Array.new(n) { MAX-rng.rand(300) }
                   end
          sort_invariants(api, sample, check)
        end
      end
    }
  end

  def occupancy(keys, w, cap)
    changes = ([0,w] + keys.map { |x| x % w + 1 }).uniq.sort
    changes.each_cons(2).sum do |a,b|
      sizes = keys.map { |x| (x-a).div(w) }.tally
      sizes.values.all? { |size| size <= cap } ? b-a : 0
    end
  end

  def intervals(api)
    {
      'counts empty, singleton, repeated and separated unsigned endpoint inputs' => lambda do |check|
        [[[],MAX,1,MAX], [[MAX],MAX,1,MAX], [[MAX,MAX],MAX,1,0], [[0,MAX],MAX,1,MAX],
         [[MAX-65,MAX],MAX,1,65], [[0,1,2],100,3,100], [[4,6],5,1,2]].each do |keys,w,c,answer|
          check.equal_value(answer, api.count(keys.freeze,w,c))
        end
      end,
      'rejects out-of-domain widths and capacities' => lambda do |check|
        [[0,1],[-1,1],[MAX+1,1],[5,0],[5,-1]].each do |w,c|
          check.raises(ArgumentError) { api.count([],w,c) }
        end
      end,
      'agrees with direct bucket occupancy on all small sorted multisets' => lambda do |check|
        (0..4).each do |n|
          [0,1,2,3].repeated_combination(n) do |keys|
            [1,2,3,4,5,7].each do |w|
              (1..n+1).each { |c| check.equal_value(occupancy(keys,w,c), api.count(keys.freeze,w,c)) }
            end
          end
        end
      end,
      'handles broad windows, wrapping exclusions and the 64-bit mask boundary' => lambda do |check|
        rng = Random.new(72014)
        500.times do |i|
          w = [63,64,65,97,127,257,2**63,MAX][i % 8]
          keys = [rng.rand(257)]
          (3+i%14).times { keys << keys.last + [0,1,62,63,64,65,66,80,100,120,127,130,200,300].sample(random: rng) }
          offset = i.odd? ? MAX-keys.last : 0
          keys.map! { |x| offset+x }
          c = 1+i%3
          check.equal_value(occupancy(keys,w,c), api.count(keys.freeze,w,c))
        end
      end
    }
  end

  def native(api)
    {
      'preserves the ordinary Array and agrees with independent unsigned order' => lambda do |check|
        [0,3,MAX].repeated_permutation(4) { |a| sort_invariants(api, a, check) }
        [[],[7],[12,8,0,4],[1,0,8,12],[0,0,0,12]].zip(%w[trivial trivial placed pairs collision_fallback]).each do |a,route|
          check.equal_value(route, sort_invariants(api, a, check))
        end
      end,
      'rejects bounds, key types, frozen arrays and nonarrays before changing input' => lambda do |check|
        [[-1,RangeError],[MAX+1,RangeError],[nil,TypeError],[1.5,TypeError]].each do |bad,err|
          keys = [9,bad,0]
          check.raises(err) { api.sort!(keys) }
          check.equal_value([9,bad,0], keys)
        end
        check.raises(FrozenError) { api.sort!([3,1].freeze) }
        check.raises(TypeError) { api.sort!('x') }
        check.raises(TypeError) { api.sort!(Class.new(Array).new) }
      end
    }
  end

  def for_port(slug, api)
    result = slug.end_with?('-counter') ? intervals(api) : sorting(slug, api)
    if slug == 'mean-width-pair-sort'
      require_relative '../../../mean-width-pair-sort/ruby/lib/mean_width_pair_sort/native'
      require_relative 'native_protocol'
      NativeProtocolContracts.cases(api::Native).each do |name, body|
        result["native ABI protocol double: #{name}"] = body
      end
      if ENV.key?('MWPS_NATIVE_LIB')
        native_api = api::Native.load(ENV.fetch('MWPS_NATIVE_LIB'))
        native(native_api).each { |name, body| result["optional native ABI 1: #{name}"] = body }
      end
    end
    result
  end
end
