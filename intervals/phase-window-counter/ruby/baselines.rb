# frozen_string_literal: true

module PhaseBaselines
  def self.forbidden(keys, w, c)
    (keys.length-c).times do |i|
      x, y = keys[i], keys[i+c]
      gap = y-x
      next if gap >= w
      if gap.zero?
        yield 0, w
        return
      end
      a, b = y % w + 1, x % w + 1
      if a < b
        yield a, b
      else
        yield a, w if a < w
        yield 0, b
      end
    end
  end

  def self.event_sweep(keys, w, c)
    events = []
    forbidden(keys, w, c) { |a,b| events << [a,1] << [b,-1] }
    events.sort!
    valid = last = depth = 0
    events.each do |pos, change|
      valid += pos-last if depth.zero?
      last = pos
      depth += change
    end
    valid + (depth.zero? ? w-last : 0)
  end

  def self.dense_difference(keys, w, c)
    diff = Array.new(w+1, 0)
    forbidden(keys, w, c) { |a,b| diff[a] += 1; diff[b] -= 1 }
    valid = depth = 0
    w.times do |i|
      depth += diff[i]
      valid += 1 if depth.zero?
    end
    valid
  end

  def self.bitset(keys, w, c)
    valid = (1 << w)-1
    forbidden(keys, w, c) do |a,b|
      valid &= ~(((1 << (b-a))-1) << a)
      break if valid.zero?
    end
    # Ruby Integer has no popcount; this encodes only the active bit width.
    valid.to_s(2).count('1')
  end

  def self.direct(keys, w, c)
    valid = 0
    w.times do |phase|
      previous = nil
      multiplicity = 0
      ok = keys.all? do |x|
        bucket = (x-phase).div(w)
        multiplicity = bucket == previous ? multiplicity+1 : 1
        previous = bucket
        multiplicity <= c
      end
      valid += 1 if ok
    end
    valid
  end
end
