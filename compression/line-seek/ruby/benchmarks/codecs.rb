# frozen_string_literal: true

require "fiddle/import"

module Codecs
  module Library
    extend Fiddle::Importer
    dlload ENV.fetch("LINE_SEEK_CODECS"), Fiddle::Handle::DEFAULT
    extern "size_t ZSTD_compressBound(size_t)"
    extern "unsigned int ZSTD_isError(size_t)"
    extern "const char* ZSTD_getErrorName(size_t)"
    extern "size_t line_seek_compress(void*, size_t, const void*, size_t)"
    extern "void* ZSTD_seekable_create()"
    extern "size_t ZSTD_seekable_free(void*)"
    extern "size_t ZSTD_seekable_initFile(void*, void*)"
    extern "size_t ZSTD_seekable_decompress(void*, void*, size_t, unsigned long long)"
    extern "void* fopen(const char*, const char*)"
    extern "int fclose(void*)"
    extern "void* line_seek_open_bgzf(const char*)"
    extern "long line_seek_read_bgzf(void*, void*, size_t, long long)"
    extern "int line_seek_close_bgzf(void*)"
  end

  def self.check(size)
    raise Library.ZSTD_getErrorName(size).to_s unless Library.ZSTD_isError(size).zero?
    size
  end

  def self.compress(data)
    output = "\0".b * Library.ZSTD_compressBound(data.bytesize)
    size = check(Library.line_seek_compress(output, output.bytesize, data, data.bytesize))
    output.byteslice(0, size)
  end

  class Seekable
    def initialize(path)
      @file = Library.fopen(path, "rb")
      raise IOError, path if @file.null?
      @reader = Library.ZSTD_seekable_create
      raise NoMemoryError if @reader.null?
      Codecs.check(Library.ZSTD_seekable_initFile(@reader, @file))
    rescue Exception
      close
      raise
    end

    def read(offset, size)
      output = "\0".b * size
      actual = Codecs.check(Library.ZSTD_seekable_decompress(@reader, output, size, offset))
      raise IOError, "short Zstandard read" unless actual == size
      output
    end

    def close
      Library.ZSTD_seekable_free(@reader) if @reader && !@reader.null?
      Library.fclose(@file) if @file && !@file.null?
      @reader = @file = nil
    end
  end

  class BGZF
    def initialize(path)
      @file = Library.line_seek_open_bgzf(path)
      raise IOError, path if @file.null?
    end

    def read(offset, size)
      output = "\0".b * size
      actual = Library.line_seek_read_bgzf(@file, output, size, offset)
      raise IOError, "short BGZF read" unless actual == size
      output
    end

    def close
      Library.line_seek_close_bgzf(@file)
    end
  end

  def self.open(path, kind)
    case kind
    when :plain then File.open(path, "rb")
    when :seekable then Seekable.new(path)
    when :bgzf then BGZF.new(path)
    else raise ArgumentError, kind
    end
  end
end
