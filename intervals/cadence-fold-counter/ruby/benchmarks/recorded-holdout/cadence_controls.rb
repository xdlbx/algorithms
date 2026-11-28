# frozen_string_literal: true
require_relative '../../lib/cadence_fold_counter'
require_relative '../../../../anchor-mask-counter/ruby/lib/anchor_mask_counter'
require_relative '../../../../anchor-mask-counter/ruby/benchmarks/projected'
require_relative '../../../../phase-window-counter/ruby/lib/phase_window_counter'
require_relative '../../../../phase-window-counter/ruby/baselines'
require_relative '../../../../phase-window-counter/python/benchmarks/public-workloads/controls/early'

module CadenceControls
  extend self
def scalar(keys, w, c)
  Projected.dispatch(keys, w, c) { |data, width, cap, anchor, length| scalar_anchored(data, width, cap, anchor, length) }
end

def scalar_anchored(keys, w, c, anchor, length)
  limit = keys.length - c
  valid = 0
  length.times do |j|
    phase = (anchor + j) % w
    i = 0
    while i < limit
      x = keys[i]
      gap = keys[i+c] - x
      if gap < w
        r = x % w
        distance = phase > r ? phase-r : w-(r-phase)
        break if distance > gap
      end
      i += 1
    end
    valid += 1 if i == limit
  end
  valid
end

  # Common exact integer union for the study controls. Each yielded pair
  # describes depth consecutive residues ending at the event's residue.
  def union(w)
    if w <= 4096
      full = (1 << w) - 1
      mask = 0
      add = lambda do |x,d|
        return 0 if d == w
        stop = x % w + 1
        start = stop - d
        mask |= start >= 0 ? ((1 << d)-1) << start : ((1 << stop)-1) | (full ^ ((1 << (w+start))-1))
        return 0 if mask == full
        nil
      end
      return 0 if yield(add) == 0
      w - mask.to_s(2).count('1')
    else
      spans = []
      add = lambda do |x,d|
        return 0 if d == w
        stop = x % w + 1
        start = stop - d
        if start < 0
          spans << [w+start,w]
          start = 0
        end
        spans << [start,stop]
        nil
      end
      return 0 if yield(add) == 0
      valid, cursor = w,0
      spans.sort!.each do |a,b|
        next if b <= cursor
        valid -= b - [a,cursor].max
        cursor = b
      end
      valid
    end
  end

  def unfolded(xs,w,c)
    return w if xs.length <= c
    union(w) do |add|
      i = 0
      while i < xs.length-c
        x = xs[i]
        d = w - xs[i+c] + x
        break 0 if d > 0 && add.call(x,d) == 0
        i += 1
      end
    end
  end

  def survivor(xs,w,c)
    return w if xs.length <= c
    return PhaseWindowCounter.count(xs,w,c) if w > 4096
    live = (1 << w)-1
    i = 0
    while i < xs.length-c
      x = xs[i]
      gap = xs[i+c] - x
      if gap < w
        return 0 if gap.zero?
        strip = ((1 << gap)-1) << (x%w+1)
        live &= strip | (strip >> w)
        return 0 if live.zero?
      end
      i += 1
    end
    live.to_s(2).count('1')
  end

  def envelope(xs,w,c)
    n = xs.length
    return w if n <= c
    return 0 if xs[-1]-xs[0] <= ((n-1)/c-1)*w
    unfolded(xs,w,c)
  end

  def runs(xs,w,c)
    n = xs.size
    return w if n <= c
    union(w) do |add|
      [c,n-c].min.times do |r|
        origin = prev = xs[r]
        d = 0
        (r+c).step(n-1,c) do |i|
          v = xs[i]
          gap = w - v + prev
          if gap >= 0
            d += gap
            return 0 if d >= w
          else
            return 0 if d > 0 && add.call(origin,d) == 0
            origin,d = v,0
          end
          prev = v
        end
        return 0 if d > 0 && add.call(origin,d) == 0
      end
      nil
    end
  end

  def drawdown(xs,w,c)
    n = xs.length
    return w if n <= c
    [c,n-c].min.times do |lane|
      lag = 0
      lane.step(n-c-1,c) do |i|
        lag += w - (xs[i+c]-xs[i])
        return 0 if lag >= w
        lag = 0 if lag < 0
      end
    end
    PhaseWindowCounter.count(xs,w,c)
  end

  def progression(xs,w,c)
    n = xs.length
    return w if n <= c
    gap = xs[c]-xs[0]
    return 0 if gap.zero?
    i = c+1
    while i < n
      return PhaseWindowCounter.count(xs,w,c) if xs[i]-xs[i-c] != gap
      i += 1
    end
    return w if gap >= w
    union(w) do |add|
      [c,n-c].min.times do |lane|
        return 0 if add.call(xs[lane], [w,(n-1-lane)/c*(w-gap)].min) == 0
      end
      nil
    end
  end

  METHODS = {
    'anchor-mask'=>AnchorMaskCounter.method(:count), 'phase-window'=>PhaseWindowCounter.method(:count),
    'anchor-scalar'=>method(:scalar), 'anchor-difference'=>Projected.method(:count),
    'endpoint-sweep'=>PhaseBaselines.method(:event_sweep), 'dense-difference'=>PhaseBaselines.method(:dense_difference),
    'bitset'=>PhaseBaselines.method(:bitset), 'direct'=>PhaseBaselines.method(:direct),
    'early-proof'=>EarlyProof.method(:count), 'separated'=>EarlyProof.method(:separated),
    'crowded'=>EarlyProof.method(:crowded), 'unfolded-word'=>method(:unfolded), 'survivor-word'=>method(:survivor),
    'span-guard'=>method(:envelope), 'run-fold'=>method(:runs), 'excursion-fold'=>CadenceFoldCounter.method(:count),
    'drawdown-probe'=>method(:drawdown), 'progression-guard'=>method(:progression)
  }.freeze
end
