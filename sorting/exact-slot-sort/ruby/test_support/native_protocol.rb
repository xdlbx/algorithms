# frozen_string_literal: true

# Test-only ABI dependency for results that a healthy ABI-1 library cannot induce
# on demand. Real native integration uses the unmodified Fiddle module.
module NativeProtocolContracts
  module_function

  def with_library_double(native_class, version:, status: nil)
    # The Ruby wrapper hands private packed storage to the function. Overwrite
    # that storage before returning an error, so preservation of the caller's
    # Array tests an actual writeback boundary.
    exported = {
      'mwps_abi_version' => -> { version },
      'mwps_sort_u64_v1' => lambda do |storage, count|
        storage[0, 8] = [99].pack('Q') if count.positive?
        status
      end
    }
    handle = Object.new
    handle.define_singleton_method(:[]) { |name| exported.fetch(name) }
    functions = Class.new
    functions.define_singleton_method(:new) { |callable, _arguments, _result| callable }
    ffi = Module.new
    ffi.const_set(:Function, functions)
    %i[TYPE_INT TYPE_VOIDP TYPE_SIZE_T].each { |type| ffi.const_set(type, ::Fiddle.const_get(type)) }
    ffi.define_singleton_method(:dlopen) { |_path| handle }
    raise 'unexpected class-local Fiddle binding' if native_class.const_defined?(:Fiddle, false)

    # Replace lookup only inside this wrapper in the current serial test process.
    # Fiddle itself and the global library loader remain available to other code.
    native_class.const_set(:Fiddle, ffi)
    begin
      yield
    ensure
      native_class.send(:remove_const, :Fiddle)
    end
  end

  def cases(native_class)
    checks = {
      'rejects an incompatible reported ABI version' => lambda do |check|
        with_library_double(native_class, version: 2) do
          check.raises(RuntimeError) { native_class.load(__FILE__) }
        end
      end
    }
    {
      'allocation failure' => [-2, NoMemoryError],
      'buffer rejection' => [-1, ArgumentError],
      'unknown status' => [4, RuntimeError],
      'unknown negative status' => [-3, RuntimeError]
    }.each do |description, (status, expected_error)|
      checks["preserves the public array after #{description}"] = lambda do |check|
        with_library_double(native_class, version: 1, status: status) do
          adapter = native_class.load(__FILE__)
          keys = [9, 0, 1]
          original = keys
          check.raises(expected_error) { adapter.sort!(keys) }
          check.same(original, keys)
          check.equal_value([9, 0, 1], keys)
        end
      end
    end
    checks
  end
end
