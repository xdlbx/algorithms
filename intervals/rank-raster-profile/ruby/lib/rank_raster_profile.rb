# frozen_string_literal: true

# Exact peak histogram of every integer origin of a fixed-width time grid.
module RankRasterProfile
  MAX = (1 << 64) - 1
  module_function

  def profile(xs, w)
    raise ArgumentError, 'width must be a positive uint64' unless w.is_a?(Integer) && w.between?(1, MAX)
    n = xs.size
    return [[n, w]] if n < 2 || xs[0] == xs[-1]
    first = xs[0]
    span = xs[-1] - first
    return sparse(xs, w) if w > 65_536 || span >= 4 << 20 || span > 16 * n
    rows = (span + w) / w + 1
    ranks = Array.new((rows + 1) * w, 0)
    xs.each_with_index { |x, i| ranks[w + x - first + 1] = i + 1 }
    carry = 0
    (w + 1).upto(w + span + 1) do |t|
      if ranks[t].zero?
        ranks[t] = carry
      else
        carry = ranks[t]
      end
    end
    tail = w + span + 1
    ranks.fill(n, tail, ranks.size - tail)
    peaks = Array.new(w, 0)
    rows.times do |r|
      start = r * w
      w.times do |p|
        load = ranks[start + w + p] - ranks[start + p]
        peaks[p] = load if load > peaks[p]
      end
    end
    peaks.tally.sort
  end

  def sparse(xs, w)
    bins = Hash.new(0)
    moves = []
    xs.each do |x|
      b, r = x.divmod(w)
      bins[b] += 1
      moves << [r + 1, b] if r + 1 < w
    end
    counts = Hash.new(0)
    bins.each_value { |v| counts[v] += 1 }
    top = bins.values.max
    areas = Hash.new(0)
    last = 0
    moves.sort!.each do |p, b|
      if p != last
        top -= 1 while counts[top].zero?
        areas[top] += p - last
        last = p
      end
      a, z = bins[b], bins[b - 1]
      bins[b] = a - 1
      bins[b - 1] = z + 1
      counts[a] -= 1
      counts[a - 1] += 1
      counts[z] -= 1
      counts[z + 1] += 1
      top = z + 1 if z + 1 > top
    end
    top -= 1 while counts[top].zero?
    areas[top] += w - last
    areas.sort
  end
  private_class_method :sparse

  # Native-endian packed String input is borrowed. Ruby arrays are packed per
  # call. Both APIs require the input to remain unchanged during a query.
  class Native
    def initialize(path)
      require 'fiddle'
      @library = Fiddle.dlopen(path.to_s)
      @signature = [Fiddle::TYPE_VOIDP, Fiddle::TYPE_SIZE_T, -Fiddle::TYPE_LONG_LONG,
                    Fiddle::TYPE_VOIDP, Fiddle::TYPE_SIZE_T, Fiddle::TYPE_VOIDP]
      @fn = Fiddle::Function.new(@library['rr_profile'], @signature, Fiddle::TYPE_INT)
    end

    def profile(ticks, width)
      invoke(@fn, [], ticks, width)
    end

    private

    def control(mode, ticks, width)
      @control ||= Fiddle::Function.new(@library['rr_control'], [Fiddle::TYPE_INT] + @signature, Fiddle::TYPE_INT)
      invoke(@control, [mode], ticks, width)
    end

    def invoke(function, args, ticks, width)
      unless width.is_a?(Integer) && width.between?(1, MAX)
        raise ArgumentError, 'width must be a positive uint64'
      end
      bytes = ticks.is_a?(String) ? ticks : ticks.pack('Q*')
      raise ArgumentError, 'incomplete uint64 tick' unless (bytes.bytesize % 8).zero?
      n = bytes.bytesize / 8
      first = n.zero? ? 0 : bytes.unpack1('Q')
      last = n.zero? ? 0 : bytes.unpack1('Q', offset: bytes.bytesize - 8)
      return [[n, width]] if n < 2 || first == last
      if width > 65_536 || last - first >= (4 << 20) || last - first > 16 * n
        return RankRasterProfile.profile(ticks.is_a?(String) ? bytes.unpack('Q*') : ticks, width)
      end
      cap = [width, n + 1].min
      Fiddle::Pointer.malloc(16 * cap, Fiddle::RUBY_FREE) do |output|
        Fiddle::Pointer.malloc(Fiddle::SIZEOF_SIZE_T, Fiddle::RUBY_FREE) do |length|
          status = function.call(*args, Fiddle::Pointer[bytes], n, width, output, cap, length)
          raise NoMemoryError, 'rank raster workspace allocation failed' if status == 3
          raise ArgumentError, 'invalid native profile arguments' unless status.zero?
          used = length[0, Fiddle::SIZEOF_SIZE_T].unpack1('J')
          return output[0, 16 * used].unpack('Q*').each_slice(2).to_a
        end
      end
    end
  end
end
