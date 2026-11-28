# frozen_string_literal: true
require_relative '../lib/one_spill_sort'
require_relative '../../../../sorting/exact-slot-sort/ruby/test_support/minitest_adapter'

PortMinitest.register('one-spill-sort', OneSpillSort)
