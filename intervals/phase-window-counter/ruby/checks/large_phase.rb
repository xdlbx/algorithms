# frozen_string_literal: true
require_relative '../counter'
keys = File.binread(ARGV.fetch(0)).unpack('Q<*')
puts PhaseWindowCounter.count(keys, Integer(ARGV.fetch(1)), Integer(ARGV.fetch(2)))
