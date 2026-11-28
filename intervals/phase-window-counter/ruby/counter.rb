# frozen_string_literal: true

module PhaseWindowCounter
  # Precondition: keys is sorted ascending and consists of unsigned 64-bit integers.
  def self.count(keys, w, c)
    raise ArgumentError, 'w must be positive uint64 and c positive' unless w.between?(1, (1 << 64)-1) && c >= 1
    windows = keys.length-c
    return w if windows <= 0
    left, right = 0, w-1
    saw_wrap = false
    windows.times do |i|
      x, y = keys[i], keys[i+c]
      gap = y-x
      next if gap >= w
      return 0 if gap.zero?
      start, finish = (x % w + 1) % w, y % w
      if start <= finish
        left = start if start > left
        right = finish if finish < right
        return 0 if left > right
      else
        saw_wrap = true
      end
    end
    return right-left+1 unless saw_wrap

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
end
