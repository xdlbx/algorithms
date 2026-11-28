# frozen_string_literal: true
require_relative '../lib/cadence_fold_counter'
module CadenceCases
  def self.each
    # The same 2,048-tick gap has 2,048 valid origins. Shifting it
    # across phase zero exercises both circular forms at sparse width 4,097.
    [0, 2048, 2049].each do |start|
      yield([start, start + 2048], 4097, 1, 2048)
    end
    0.upto(6) do |n|
      (0..6).to_a.repeated_combination(n) do |xs|
        [2, 3, 8, 4097, 2**64-1].each do |w|
          cuts = ([0, w] + xs.map { |x| x % w + 1 }).uniq.sort
          [1, 2, 5].each do |c|
            answer = cuts.each_cons(2).sum do |p, stop|
              ((xs.map { |x| (x-p).div(w) }.tally.values.max || 0) <= c) ? stop-p : 0
            end
            yield xs, w, c, answer
          end
        end
      end
    end
  end
end

module CadenceFoldCounterEdges
  def self.check
      raise unless CadenceFoldCounter.send(:enum_for, :excursions, [4, 4, 5], 9, 1).to_a == [[4, 9]]
      raise unless CadenceFoldCounter.count([5000, 5001, 15000, 15001], 4097, 1) == 0
      begin
        CadenceFoldCounter.count([], 0, 1)
      rescue ArgumentError
        return
      end
      raise 'invalid width accepted'
  end
end
