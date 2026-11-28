# frozen_string_literal: true

module AnchorMaskCounter
  # Keys must be sorted unsigned 64-bit coordinates.
  def self.count(keys, w, c)
    raise ArgumentError, 'w must be positive uint64 and c positive' unless w.between?(1, (1 << 64)-1) && c >= 1
    windows = keys.length - c
    return w if windows <= 0

    return word(keys,w,c,0,w,windows) if w <= 64
    left, right = 0, w-1
    saw_wrap = false
    windows.times do |i|
      x, y = keys[i], keys[i+c]
      gap = y-x
      next if gap >= w
      return 0 if gap.zero?
      start = (x+1) % w
      return word(keys,w,c,start,gap,windows) if gap <= 64
      finish = y % w
      if start <= finish
        left = start if left < start
        right = finish if finish < right
        return 0 if left > right
      else
        saw_wrap = true
      end
    end
    return right-left+1 unless saw_wrap
    finish_exclusions(keys,w,c,windows,left,right)
  end

  def self.word(keys,w,c,anchor,d,windows)
    mask = (1 << d) - 1
    windows.times do |i|
      x, y = keys[i], keys[i+c]
      gap = y-x
      next if gap >= w
      return 0 if gap.zero?
      a, b = (x+1-anchor) % w, (y-anchor) % w
      below = (1 << (a < d ? a : d)) - 1
      through = (1 << (b < d ? b+1 : d)) - 1
      mask &= a <= b ? (through & ~below) : (through | ~below)
      return 0 if mask.zero?
    end
    count = 0
    until mask.zero?
      mask &= mask-1
      count += 1
    end
    count
  end

  def self.finish_exclusions(keys,w,c,windows,left,right)
    exclusions = []
    windows.times do |i|
      x, y = keys[i], keys[i+c]
      next if y-x >= w
      start, finish = (x % w + 1) % w, y % w
      next unless start > finish
      a = [left, finish+1].max
      b = [right, start-1].min
      exclusions << [a,b] if a <= b
    end
    exclusions.sort!
    valid = right-left+1
    cursor = left
    exclusions.each do |a, b|
      a = cursor if a < cursor
      if a <= b
        valid -= b-a+1
        cursor = b+1
      end
    end
    valid
  end
  private_class_method :finish_exclusions, :word
end
