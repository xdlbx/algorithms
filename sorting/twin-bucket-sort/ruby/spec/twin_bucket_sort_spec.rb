# frozen_string_literal: true
require_relative '../lib/twin_bucket_sort'
require_relative '../../../../sorting/exact-slot-sort/ruby/test_support/rspec_adapter'

PortRSpec.register('twin-bucket-sort', TwinBucketSort)
