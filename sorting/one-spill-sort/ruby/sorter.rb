# frozen_string_literal: true

module OneSpillSort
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
    double = nil
    spill = nil
    keys.each do |key|
      slot = (key >> shift) - first_bin
      if slots[slot].nil?
        slots[slot] = key
      elsif double.nil?
        double = slot
        spill = key
      else
        keys.sort!
        return 'collision_fallback'
      end
    end

    if double.nil?
      keys.replace(slots)
      return 'placed'
    end
    hole = slots.index(nil)
    slots.delete_at(hole)
    double -= 1 if hole < double
    if spill < slots[double]
      slots[double], spill = spill, slots[double]
    end
    slots.insert(double + 1, spill)
    keys.replace(slots)
    'repaired'
  end
end
