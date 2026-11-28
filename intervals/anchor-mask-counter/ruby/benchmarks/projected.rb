# frozen_string_literal: true
require_relative '../lib/anchor_mask_counter'

module Projected
  def self.dispatch(keys,w,c)
    raise ArgumentError, 'w must be positive uint64 and c positive' unless w.between?(1, (1 << 64)-1) && c >= 1
    windows = keys.length - c
    return w if windows <= 0

    return yield(keys,w,c,0,w) if w <= 64
    left, right = 0, w-1
    saw_wrap = false
    windows.times do |i|
      x, y = keys[i], keys[i+c]
      gap = y-x
      next if gap >= w
      return 0 if gap.zero?
      start = (x+1) % w
      return yield(keys,w,c,start,gap) if gap <= 64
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
    AnchorMaskCounter.send(:finish_exclusions, keys,w,c,windows,left,right)
  end

  def self.count(keys,w,c)
    dispatch(keys,w,c) { |data,width,cap,anchor,length| region(data,width,cap,anchor,length) }
  end

  def self.region(keys,w,c,anchor,length)
    windows=keys.length-c
    left = 0
    right = length - 1
    delta = nil
    windows.times do |i|
      x, y = keys[i], keys[i+c]
      gap = y-x
      next if gap >= w
      return 0 if gap.zero?
      a, b = (x+1-anchor) % w, (y-anchor) % w
      if a <= b
        left = a if a > left
        right = b if b < right
        return 0 if left > right
      elsif b < right && left < a
        if b < left
          return 0 if a > right
          left = a
        elsif a > right
          right = b
        elsif b+1 < a
          delta ||= Array.new(length + 1, 0)
          delta[b+1] += 1
          delta[a] -= 1
        end
      end
    end
    return right-left+1 unless delta
    live = cover = 0
    (0..right).each do |j|
      cover += delta[j]
      live += 1 if j >= left && cover.zero?
    end
    live
  end
end
