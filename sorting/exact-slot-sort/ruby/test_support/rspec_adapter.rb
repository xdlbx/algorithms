# frozen_string_literal: true
require 'rspec/core'
require 'rspec/expectations'
require_relative 'contracts'

module PortRSpec
  module Assertions
    def equal_value(wanted, actual)
      expect(actual).to eq(wanted)
    end
    def same(wanted, actual)
      expect(actual).to be(wanted)
    end
    def raises(error, &block)
      expect(&block).to raise_error(error)
    end
  end

  def self.register(slug, api)
    RSpec.describe(api) do
      include Assertions
      PortContracts.for_port(slug, api).each do |description, body|
        it(description) { body.call(self) }
      end
    end
  end
end
