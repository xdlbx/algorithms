# frozen_string_literal: true
require_relative '../lib/twin_bucket_sort'
require_relative '../../../../sorting/exact-slot-sort/ruby/test_support/minitest_adapter'

PortMinitest.register('twin-bucket-sort', TwinBucketSort)
