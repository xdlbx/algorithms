# frozen_string_literal: true

module ExactSlotSort
  # Mutates an Array of unsigned 64-bit Integer keys and returns the route.
  def self.sort!(keys)
    n = keys.length
    return 'trivial' if n < 2
    lo, hi = keys.minmax
    shift = ((hi - lo) / n).bit_length
    first_bin = lo >> shift
    if (hi >> shift) - first_bin != n - 1
      keys.sort!
      return 'range_fallback'
    end

    slots = Array.new(n)
    keys.each do |key|
      slot = (key >> shift) - first_bin
      unless slots[slot].nil?
        keys.sort!
        return 'collision_fallback'
      end
      slots[slot] = key
    end
    keys.replace(slots)
    'placed'
  end
end
