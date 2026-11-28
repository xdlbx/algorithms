# frozen_string_literal: true
require_relative '../lib/phase_window_counter'
require_relative '../../../../sorting/exact-slot-sort/ruby/test_support/minitest_adapter'

PortMinitest.register('phase-window-counter', PhaseWindowCounter)
