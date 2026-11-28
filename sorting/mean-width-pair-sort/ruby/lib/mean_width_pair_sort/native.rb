# frozen_string_literal: true
require 'fiddle'
require_relative '../mean_width_pair_sort'

module MeanWidthPairSort
  class Native
    ROUTES = %w[trivial placed pairs collision_fallback].freeze
    MAX_KEY = (1 << 64) - 1
    def self.load(path)
      new(path)
    end

    def initialize(path)
      @library = Fiddle.dlopen(File.realpath(path))
      version = Fiddle::Function.new(@library['mwps_abi_version'], [], Fiddle::TYPE_INT).call
      raise RuntimeError, "expected Mean-Width ABI 1, found #{version}" unless version == 1
      @sort = Fiddle::Function.new(@library['mwps_sort_u64_v1'],
                                  [Fiddle::TYPE_VOIDP, Fiddle::TYPE_SIZE_T], Fiddle::TYPE_INT)
    end

    # Validate and sort private storage before replacing the caller's Array.
    def sort!(keys)
      raise TypeError, 'expected an ordinary Array' unless keys.instance_of?(Array)
      raise FrozenError, 'cannot sort a frozen Array' if keys.frozen?
      raise TypeError, 'expected Integer keys' unless keys.all?(Integer)
      unless keys.empty?
        minimum, maximum = keys.minmax
        raise RangeError, 'key outside unsigned 64-bit range' if minimum < 0 || maximum > MAX_KEY
      end
      storage = keys.pack('Q*')
      result = @sort.call(storage, keys.length)
      raise NoMemoryError, 'native Mean-Width allocation failed' if result == -2
      raise ArgumentError, 'native Mean-Width buffer rejected' if result == -1
      raise RuntimeError, "native Mean-Width sort returned #{result}" unless result.between?(0, ROUTES.length-1)
      keys.replace(storage.unpack('Q*'))
      ROUTES[result]
    end
  end
end
