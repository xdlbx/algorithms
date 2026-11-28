# frozen_string_literal: true

# Exact peak-load distribution across every integer origin of equal-width bins.
module PeakPairProfile
  module_function

  def lower_bound(values, target, lo = 0, hi = values.length)
    while lo < hi
      mid = (lo + hi) >> 1
      if values[mid] < target
        lo = mid + 1
      else
        hi = mid
      end
    end
    lo
  end

  def load_floor(xs, w)
    n = xs.length
    best = 1
    landmarks = [n, 17].min
    landmarks.times do |j|
      x = xs[j * (n - 1) / [1, landmarks - 1].max]
      start = x - x % w
      aligned = lower_bound(xs, start + w) - lower_bound(xs, start)
      copies = lower_bound(xs, x + 1) - lower_bound(xs, x)
      best = [best, (aligned + 1) / 2, copies].max
    end
    size = 4
    while size < n
      17.times do |j|
        i = j * (n - size) / 16
        span = xs[i + size - 1] - xs[i]
        bins = 1 + (span + w - 1) / w
        best = [best, (size + bins - 1) / bins].max
      end
      size *= 4
    end
    bins = 1 + (xs[-1] - xs[0] + w - 1) / w
    [best, (n + bins - 1) / bins].max
  end

  def pair_ranges(xs, w, starts, floor)
    bounds = Hash.new { |h, j| h[j] = lower_bound(xs, j * w) }
    starts.filter_map do |b|
      lo, mid, hi = bounds[b], bounds[b + 1], bounds[b + 2]
      next if hi - lo <= floor
      origin = b * w
      enter = floor - (mid - lo)
      first = enter >= 0 ? xs[mid + enter] - origin - w + 1 : 0
      spare = hi - lo - floor - 1
      last = spare < mid - lo ? xs[lo + spare] - origin : w - 1
      [origin, lo, mid, hi, first, last] if first <= last
    end
  end

  def dense(xs, w, floor, pairs, start, stop)
    peaks = Array.new(stop - start, floor)
    pairs.each do |origin, lo, mid, hi, first, last|
      first.upto(last) do |p|
        a = lower_bound(xs, origin + p, lo, mid)
        b = lower_bound(xs, origin + w + p, mid, hi)
        peaks[p - start] = b - a if b - a > peaks[p - start]
      end
    end
    peaks.tally.sort
  end

  def sparse(xs, w, floor, pairs, start, stop)
    events = []
    heights = Array.new(pairs.length, floor)
    pairs.each_with_index do |(origin, lo, mid, hi, first, last), i|
      a = lower_bound(xs, origin + first, lo, mid)
      b = lower_bound(xs, origin + w + first, mid, hi)
      events << [first, i, b - a - floor] unless b - a == floor
      last_a = lower_bound(xs, origin + last, a, mid)
      last_b = lower_bound(xs, origin + w + last, b, hi)
      a.upto(last_a - 1) { |j| events << [xs[j] - origin + 1, i, -1] }
      b.upto(last_b - 1) { |j| events << [xs[j] - origin - w + 1, i, 1] }
      if last + 1 < stop && last_b - last_a != floor
        events << [last + 1, i, floor - (last_b - last_a)]
      end
    end
    return [[floor, stop - start]] if events.empty?

    frequencies = Hash.new(0)
    frequencies[floor] = pairs.length
    areas = Hash.new(0)
    peak = floor
    last = start
    events.sort!.each do |phase, i, delta|
      if phase != last
        peak -= 1 while peak > floor && frequencies[peak].zero?
        areas[peak] += phase - last
        last = phase
      end
      old = heights[i]
      current = old + delta
      heights[i] = current
      frequencies[old] -= 1
      frequencies[current] += 1
      peak = current if current > peak
    end
    peak -= 1 while peak > floor && frequencies[peak].zero?
    areas[peak] += stop - last
    areas.sort
  end

  def slab(xs, w, floor, pairs, start, stop)
    return [[floor, stop - start]] if pairs.empty?
    if stop - start <= 4096
      phases = pairs.sum { |r| r[5] - r[4] + 1 }
      entries = pairs.sum { |r| r[3] - r[1] }
      return dense(xs, w, floor, pairs, start, stop) if phases <= 2 * entries
    end
    sparse(xs, w, floor, pairs, start, stop)
  end

  def envelope(xs, w, floor, pairs)
    return slab(xs, w, floor, pairs, 0, w) if pairs.size < 3 || w < 8
    totals = Hash.new(0)
    8.times do |part|
      start, stop = w * part / 8, w * (part + 1) / 8
      local_floor = floor
      candidates = []
      pairs.each do |origin, lo, mid, hi, first, last|
        first = [first, start].max
        last = [last, stop - 1].min
        next if first > last
        left_lo = lower_bound(xs, origin + first, lo, mid)
        right_hi = lower_bound(xs, origin + w + last, mid, hi)
        ceiling = right_hi - left_lo
        next if ceiling <= local_floor
        if first == start && last == stop - 1
          left_hi = lower_bound(xs, origin + last, left_lo, mid)
          right_lo = lower_bound(xs, origin + w + first, mid, right_hi)
          local_floor = [local_floor, right_lo - left_hi].max
        end
        candidates << [ceiling, [origin, lo, mid, hi, first, last]]
      end
      remaining = candidates.filter_map { |ceiling, pair| pair if ceiling > local_floor }
      slab(xs, w, local_floor, remaining, start, stop).each { |k, v| totals[k] += v }
    end
    totals.sort
  end

  # Input is a sorted array of unsigned 64-bit integer ticks. At phase p,
  # timestamp x belongs to bin (x-p).div(width). Duplicates are separate events.
  # Return ascending [peak_load, number_of_phases] pairs.
  def profile(ticks, width)
    unless width.is_a?(Integer) && width.between?(1, (1 << 64) - 1)
      raise ArgumentError, 'width must be a positive unsigned 64-bit integer'
    end
    n = ticks.length
    return [[n, width]] if n.zero? || ticks.first == ticks.last

    floor = load_floor(ticks, width)
    starts = {}
    floor.step(n - 1, floor + 1) do |i|
      b = ticks[i] / width
      starts[b] = starts[b - 1] = true
    end
    envelope(ticks, width, floor, pair_ranges(ticks, width, starts.keys, floor))
  end

  private_class_method :lower_bound, :load_floor, :pair_ranges, :dense, :sparse, :slab, :envelope
end
