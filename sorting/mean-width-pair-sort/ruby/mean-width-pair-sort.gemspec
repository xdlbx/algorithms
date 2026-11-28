# frozen_string_literal: true
Gem::Specification.new do |spec|
  spec.name = 'mean-width-pair-sort'
  spec.version = '0.1.1'
  spec.license = 'CC0-1.0'
  spec.authors = ['Algorithm study contributors']
  spec.summary = 'MeanWidthPairSort for lists of unsigned 64-bit keys.'
  spec.required_ruby_version = '>= 2.7'
  spec.files = ['lib/mean_width_pair_sort.rb', 'lib/mean_width_pair_sort/native.rb', 'README.md']
  spec.require_paths = ['lib']
end
