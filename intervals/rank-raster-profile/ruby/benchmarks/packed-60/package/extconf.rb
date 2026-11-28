# frozen_string_literal: true

require 'mkmf'
abort 'The packed extension requires CRuby on a POSIX system' unless RUBY_ENGINE == 'ruby' && have_header('dlfcn.h')
abort 'A POSIX dlopen implementation is required' unless have_func('dlopen', 'dlfcn.h') || have_library('dl', 'dlopen')

# The measured extension resolves all three entry points when it opens the library.
# Build the two C++ translation units into that same dynamically loaded Ruby object.
$defs << '-DRR_BENCHMARK'
$CXXFLAGS << ' -O3 -std=c++17'
create_makefile('rank_raster_packed_research/packed_rank_ext')
