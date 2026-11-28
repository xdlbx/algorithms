# frozen_string_literal: true

require "csv"
require "digest"
require "fileutils"
require_relative "../line_seek"
require_relative "codecs"

module Discovery
  FRAME_SIZES = [64, 128, 256, 512, 1024, 2048].freeze
  STRIDES = [16, 32, 64].freeze
  ROUNDS = 9
  REPEATS = 4
  Methods = Struct.new(:name, :path, :size, :build_ns, :open)

  class ByteIndex
    def initialize(path, suffix, stride, kind)
      @offsets = File.binread(path + suffix).unpack("Q<*")
      @stride = stride
      @kind = kind
      @file = Codecs.open(path, kind)
    end

    def read_lines(first, count)
      total = @offsets.first
      return "".b if count.zero? || first >= total

      count = [count, total - first].min
      slot, skip = first.divmod(@stride)
      last = (first + count + @stride - 1) / @stride
      offset = @offsets[1 + slot]
      size = @offsets[[last + 1, @offsets.length - 1].min] - offset
      bytes = @kind == :plain ? @file.pread(size, offset) : @file.read(offset, size)
      LineSeek.window(bytes, skip, count)
    end

    def close
      @file.close
    end
  end

  def self.ns
    Process.clock_gettime(Process::CLOCK_MONOTONIC, :nanosecond)
  end

  def self.write_seekable(path, frames)
    entries = []
    File.open(path, "wb") do |file|
      frames.each do |bytes|
        compressed = Codecs.compress(bytes)
        file.write(compressed)
        entries.concat([compressed.bytesize, bytes.bytesize])
      end
      # Seekable format v0.1.0 skippable-frame header and table footer, no checksum.
      footer = [entries.length / 2, 0, 0x8F92EAB1].pack("L<CL<")
      table = entries.pack("L<*") + footer
      file.write([0x184D2A5E, table.bytesize].pack("L<2"))
      file.write(table)
    end
  end

  def self.write_line_frames(path, lines, strategy, indexed)
    records = []
    first = decoded = 0
    frames = Enumerator.new do |output|
      cursor = 0
      while cursor < lines.size
        head = cursor
        frame = String.new(encoding: Encoding::BINARY)
        offsets = []
        while cursor < lines.size
          rows = cursor - head
          line = lines.fetch(cursor)
          full = strategy == :rows ? rows == 2048 : frame.bytesize + line.bytesize > LineSeek::FRAME_BYTES
          break if rows > 0 && full

          offsets << frame.bytesize if rows > 0 && (rows % LineSeek::STRIDE).zero?
          frame << line
          cursor += 1
        end
        rows = cursor - head
        offsets = [] unless indexed && rows >= LineSeek::DENSE_ROWS
        records << [first, rows, decoded, frame.bytesize, offsets.length].pack("Q<4L<") + offsets.pack("L<*")
        decoded += frame.bytesize
        first += rows
        output << frame
      end
    end
    write_seekable(path, frames)
    File.binwrite(path + ".rows", [records.length].pack("L<") + records.join)
  end

  def self.write_index(path, lines, stride)
    offsets = [lines.size, 0]
    position = 0
    lines.each_with_index do |line, i|
      offsets << position if i > 0 && (i % stride).zero?
      position += line.bytesize
    end
    offsets << position
    File.binwrite(path, offsets.pack("Q<*"))
  end

  def self.methods(input, root, bgzip)
    raw = File.binread(input)
    lines = raw.lines
    FileUtils.mkdir_p(root)
    methods = []
    # Read the actual filesystem sizes instead of estimating index overhead.
    add = lambda do |name, path, index_names, build, opener|
      total = ([path] + index_names).sum { |file| File.size(file) }
      methods << Methods.new(name, path, total, build, opener)
    end
    { "line-seek" => [:bytes, true], "line-no-index" => [:bytes, false],
      "fixed-rows-index" => [:rows, true] }.each do |name, (strategy, indexed)|
      path = File.join(root, name)
      start = ns
      write_line_frames(path, lines, strategy, indexed)
      add.call(name, path, [path + ".rows"], ns - start, -> { LineSeek::Reader.new(Codecs, path) })
    end
    start = ns
    plain = File.join(root, "plain")
    File.binwrite(plain, raw)
    plain_elapsed = ns - start
    plain_index = plain + ".s1"
    start = ns
    write_index(plain_index, lines, 1)
    add.call("plain-s1", plain, [plain_index], plain_elapsed + ns - start, -> { ByteIndex.new(plain, ".s1", 1, :plain) })
    paths = FRAME_SIZES.map do |size|
      path = File.join(root, "zstd-#{size}")
      start = ns
      frame_size = size * 1024
      frames = (0...raw.bytesize).step(frame_size).lazy.map { |i| raw.byteslice(i, frame_size) }
      write_seekable(path, frames)
      [path, :seekable, ns - start, []]
    end
    path = File.join(root, "bgzf")
    start = ns
    raise "bgzip failed" unless system(bgzip, "-i", "-I", path + ".gzi", "-c", input, out: path)
    paths << [path, :bgzf, ns - start, [path + ".gzi"]]
    paths.each do |file, kind, construction, additional|
      STRIDES.each do |stride|
        suffix = ".s#{stride}"
        start = ns
        write_index(file + suffix, lines, stride)
        add.call(File.basename(file) + suffix, file, additional + [file + suffix], construction + ns - start,
                 -> { ByteIndex.new(file, suffix, stride, kind) })
      end
    end
    [lines, Codecs.compress(raw).bytesize, methods]
  end

  def self.check_all(methods, lines, queries)
    expected = queries.map { |first, count| (lines.slice(first, count) || []).join.b }
    methods.each do |method|
      reader = method.open.call
      begin
        actual = queries.map { |first, count| reader.read_lines(first, count) }
        raise "oracle mismatch: #{method.name} at #{queries[actual.zip(expected).index { |a, e| a != e }].inspect}" unless actual == expected
      ensure
        reader.close
      end
    end
  end

  def self.query_batch(reader, queries)
    queries.each { |first, count| reader.read_lines(first, count) }
  end

  def self.measure(inputs, root, bgzip, worker, output)
    random = Random.new(worker == "A" ? 184_967 : 297_311)
    CSV.open(output, "w") do |csv|
      csv << %w[worker fixture round method archive_bytes single_frame_bytes eligible build_ns open_and_query_ns batch_ns]
      inputs.each_with_index do |input, fixture|
        lines, single, methods = methods(input, File.join(root, fixture.to_s), bgzip)
        raise "fixture length" unless lines.size == 32_768
        starts = Random.new(87_234 + fixture)
        queries = Array.new(64) { starts.rand(32_768 - 31) }.flat_map { |first| [[first, 1], [first, 32]] }
        check_all(methods, lines, queries)
        open_cost = methods.to_h do |method|
          start = ns
          reader = method.open.call
          query_batch(reader, queries)
          result = ns - start
          reader.close
          [method.name, result]
        end
        readers = methods.to_h { |method| [method.name, method.open.call] }
        begin
          ROUNDS.times do |round|
            methods.shuffle(random: random).each do |method|
              start = ns
              REPEATS.times { query_batch(readers.fetch(method.name), queries) }
              batch = (ns - start).fdiv(REPEATS)
              csv << [worker, fixture, round, method.name, method.size, single, method.size * 10 <= single * 11 ? 1 : 0,
                      method.build_ns, open_cost.fetch(method.name), batch]
            end
          end
        ensure
          readers.each_value(&:close)
        end
      end
    end
  end
end

if $PROGRAM_NAME == __FILE__
  if ARGV.length != 5 || !%w[A B].include?(ARGV[3])
    abort "Usage: ruby discover.rb fixture-directory archive-work-directory bgzip A-or-B output.csv"
  end
  input, tmp, bgzip, worker, output = ARGV
  fixtures = Array.new(8) { |i| File.join(input, "#{i}.log") }
  Discovery.measure(fixtures, tmp, bgzip, worker, output)
end
