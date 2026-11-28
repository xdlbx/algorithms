# frozen_string_literal: true

# Research reader for archives produced by benchmarks/discover.rb.
module LineSeek
  FRAME_BYTES = 256 * 1024
  DENSE_ROWS = 256
  STRIDE = 32
  LF = "\n".b

  # offset and size describe the frame's decoded byte range.
  Frame = Struct.new(:first, :rows, :offset, :size, :checkpoints)
  class Reader
    def initialize(codec, path)
      index = File.binread(path + ".rows")
      count = index.unpack1("L<")
      cursor = 4
      @frames = Array.new(count) do
        first, rows, offset, size, entries = index.unpack("Q<4L<", offset: cursor)
        cursor += 36
        checkpoints = index.unpack("L<#{entries}", offset: cursor)
        cursor += 4 * entries
        Frame.new(first, rows, offset, size, checkpoints)
      end
      @source = codec.open(path, :seekable)
    end

    def close
      @source.close
    end

    def read_lines(first, count)
      unless first.is_a?(Integer) && count.is_a?(Integer) && first >= 0 && count >= 0
        raise ArgumentError, "first and count must be nonnegative integers"
      end
      result = String.new(encoding: Encoding::BINARY)
      return result if count.zero?

      frame_index = @frames.bsearch_index { |frame| first < frame.first + frame.rows }
      return result unless frame_index

      while count > 0 && frame_index < @frames.length
        frame = @frames[frame_index]
        local = first - frame.first
        taken = [count, frame.rows - local].min
        data = @source.read(frame.offset, frame.size)
        slot = [local / STRIDE, frame.checkpoints.length].min
        pos = slot.zero? ? 0 : frame.checkpoints[slot - 1]
        result << LineSeek.window(data, local - slot * STRIDE, taken, pos)
        first += taken
        count -= taken
        frame_index += 1
      end
      result
    end
  end

  def self.window(data, skip, count, pos = 0)
    skip.times { pos = data.index(LF, pos) + 1 }
    finish = pos
    count.times do
      ending = data.index(LF, finish)
      return data.byteslice(pos, data.bytesize - pos) unless ending

      finish = ending + 1
    end
    data.byteslice(pos, finish - pos)
  end
end
