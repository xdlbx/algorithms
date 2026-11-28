# frozen_string_literal: true
require 'mkmf'

abort 'CRuby is required for the comparison extension' unless RUBY_ENGINE == 'ruby'
abort 'This extension requires a POSIX dynamic loader' unless have_header('dlfcn.h')
unless have_func('dlopen', 'dlfcn.h') || have_library('dl', 'dlopen')
  abort 'dlopen is unavailable'
end
create_makefile('packed_rank_ext')
