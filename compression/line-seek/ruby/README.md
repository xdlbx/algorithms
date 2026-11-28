# Line Seek in Ruby

**Research only.** The prototype missed the speed and storage qualification in the HDFS discovery. The recommended methods vary with the fixture. [Measured controls and study verdict](../README.md#performance-comparisons)

## Overview and API

`LineSeek::Reader#read_lines(first, count)` returns a binary string with the original newline bytes. Use zero-based starts and nonnegative counts. Requests crossing EOF are clipped. [Problem and worked example](../README.md#what-problem-does-this-solve)

## Source usage

Run the [codec build and fixture setup](benchmarks/) first. The benchmark creates the seekable archive and its matching `.rows` file. The reader expects a trusted archive and index produced together by that writer.

```ruby
require_relative "compression/line-seek/ruby/line_seek"
require_relative "compression/line-seek/ruby/benchmarks/codecs"

archive = LineSeek::Reader.new(Codecs, "/tmp/line-seek-study/worker-A/0/line-seek")
begin
  $stdout.binmode
  $stdout.write(archive.read_lines(0, 32))
ensure
  archive.close
end
```

## Tests

The reproduction guide runs exact-byte checks for empty inputs, LF and CRLF, binary payloads, unterminated final lines, oversize lines and cross-frame reads. Both benchmark workers also compare all outputs with a binary line-split oracle before timing. [Executable test](benchmarks/test_discovery.rb) · [Lean proof](../LineSeek.lean)

## Version and registry

Use the research sources at a pinned repository commit. This discovery prototype has no package or versioned release.
