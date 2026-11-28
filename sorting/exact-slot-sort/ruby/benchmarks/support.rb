# frozen_string_literal: true
require_relative '../../../exact-slot-sort/ruby/sorter'
require_relative '../../../one-spill-sort/ruby/sorter'
require_relative '../../../twin-bucket-sort/ruby/sorter'
require_relative '../../../any-spacing-pair-sort/ruby/sorter'
require_relative '../../../mean-width-pair-sort/ruby/sorter'
# Keys are the historical method IDs used by the timing CSV.
SORTERS = {
  'dyadic-strict' => ExactSlotSort,
  'dyadic-one-spill' => OneSpillSort,
  'dyadic-pair-buckets' => TwinBucketSort,
  'spacing-pair-sort' => AnySpacingPairSort,
  'mean-width-pair-sort' => MeanWidthPairSort
}.freeze
