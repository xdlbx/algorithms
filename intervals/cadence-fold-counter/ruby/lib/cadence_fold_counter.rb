# frozen_string_literal: true

module CadenceFoldCounter
  module_function

  def excursions(keys, width, capacity)
    n = keys.length
    [capacity, n - capacity].min.times do |lane|
      peak = deadline = keys[lane]
      depth = 0
      (lane + capacity).step(n - 1, capacity) do |i|
        tick = keys[i]
        deadline += width
        if tick >= deadline
          yield peak, depth if depth.positive?
          depth = 0
          peak = deadline = tick
        else
          lag = deadline - tick
          if lag >= width
            yield peak, width
            return
          end
          depth = lag if lag > depth
        end
      end
      yield peak, depth if depth.positive?
    end
  end

  def sparse_count(keys, w, c)
    spans = []
    excursions(keys, w, c) do |peak, depth|
      return 0 if depth == w
      stop = peak % w + 1
      start = stop - depth
      if start.negative?
        spans << [w + start, w]
        start = 0
      end
      spans << [start, stop]
    end
    valid = w
    cursor = 0
    spans.sort!.each do |start, stop|
      if stop > cursor
        valid -= stop - [start, cursor].max
        cursor = stop
      end
    end
    valid
  end

  # Count all integer origins where every bin has at most c observations.
  # The input must be sorted and contain unsigned 64-bit integer coordinates.
  def count(keys, w, c)
    raise ArgumentError unless w.between?(1, (1 << 64) - 1) && c >= 1
    return w if keys.length <= c
    return sparse_count(keys, w, c) if w > 4096
    all = (1 << w) - 1
    mask = 0
    excursions(keys, w, c) do |peak, depth|
      return 0 if depth == w
      stop = peak % w + 1
      start = stop - depth
      if start >= 0
        mask |= ((1 << depth) - 1) << start
      else
        mask |= ((1 << stop) - 1) | (all ^ ((1 << (w + start)) - 1))
      end
      return 0 if mask == all
    end
    w - mask.to_s(2).count('1')
  end

  private_class_method :excursions, :sparse_count
end
