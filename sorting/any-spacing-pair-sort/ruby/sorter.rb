# frozen_string_literal: true

module AnySpacingPairSort
  # Mutates an Array of unsigned 64-bit Integer keys and returns the route.
  def self.sort!(keys)
    n = keys.length
    return 'trivial' if n < 2
    lo, hi = keys.minmax
    shift = (((hi - lo) / n) + 1).bit_length - 1
    base = lo >> shift
    bins = (hi >> shift) - base + 1
    first = Array.new(bins)
    second = Array.new(bins)
    has_pair = false
    keys.each do |key|
      slot = (key >> shift) - base
      if first[slot].nil?
        first[slot] = key
      elsif second[slot].nil?
        second[slot] = key
        has_pair = true
      else
        keys.sort!
        return 'collision_fallback'
      end
    end

    out = 0
    first.each_with_index do |a, i|
      next if a.nil?
      b = second[i]
      unless b.nil?
        a, b = b, a if b < a
        keys[out] = a
        out += 1
        a = b
      end
      keys[out] = a
      out += 1
    end
    has_pair ? 'pairs' : 'placed'
  end
end
