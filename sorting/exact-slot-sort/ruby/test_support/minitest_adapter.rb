# frozen_string_literal: true
require 'minitest/autorun'
require_relative 'contracts'

module PortMinitest
  class Contract < Minitest::Test
    alias equal_value assert_equal
    alias same assert_same
    alias raises assert_raises
  end

  def self.register(slug, api)
    klass = const_set(api.name + 'Contract', Class.new(Contract))
    PortContracts.for_port(slug, api).each do |description, body|
      klass.define_method("test_#{description}") { body.call(self) }
    end
  end
end
