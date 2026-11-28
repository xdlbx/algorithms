# frozen_string_literal: true

# Independent baseline: project the time-ordered sliding-count plateaus onto
# the circle and assign their union in descending occupancy order.
module FoldedScan
  module_function

  def find(parent, i)
    while i != parent[i]
      parent[i] = parent[parent[i]]
      i = parent[i]
    end
    i
  end

  def profile(xs, w)
    raise ArgumentError, 'width must be a positive uint64' unless w.between?(1, (1 << 64)-1)
    n = xs.length
    return [[n, w]] if n < 2
    left = upper = same = run = 0
    previous = -1
    xs.each_with_index do |x, right|
      left += 1 while x - xs[left] >= w
      size = right + 1 - left
      upper = size if size > upper
      run = x == previous ? run + 1 : 1
      same = run if run > same
      previous = x
    end
    bins = 1 + (xs[-1] - xs[0] + w - 1) / w
    floor = [same, (upper+1)/2, (n+bins-1)/bins].max
    return [[floor,w]] if floor == upper
    levels = {}
    enter = leave = count = 0
    previous = xs[0]-w+1
    while leave < n
      out = xs[leave]+1
      inc = enter < n ? xs[enter]-w+1 : out
      t = inc < out ? inc : out
      if t > previous && count > floor
        length = t-previous
        if length >= w
          floor = count
          return [[floor,w]] if floor == upper
        else
          start = previous % w
          stop = start + length
          spans = (levels[count] ||= [])
          if stop <= w
            spans << [start,stop]
          else
            spans << [start,w] << [0,stop-w]
          end
        end
      end
      if enter < n && inc == t
        x = xs[enter]; first = enter; enter += 1
        enter += 1 while enter < n && xs[enter] == x
        count += enter-first
      end
      if out == t
        x = xs[leave]; first = leave; leave += 1
        leave += 1 while leave < n && xs[leave] == x
        count -= leave-first
      end
      previous = t
    end
    heights = levels.keys.select { |h| h > floor }.sort.reverse
    return [[floor,w]] if heights.empty?
    edges = nil
    if w <= [65536,8*n].min
      parent = Array.new(w+1) { |i| i }
    else
      pos = {0=>nil,w=>nil}
      heights.each { |h| levels[h].each { |a,b| pos[a]=nil; pos[b]=nil } }
      edges = pos.keys.sort
      edges.each_with_index { |v,i| pos[v]=i }
      parent = Array.new(edges.length) { |i| i }
    end
    out = []
    remaining = w
    heights.each do |h|
      assigned = 0
      levels[h].each do |a,b|
        i = find(parent, edges ? pos[a] : a)
        stop = edges ? pos[b] : b
        while i < stop
          assigned += edges ? edges[i+1]-edges[i] : 1
          parent[i] = find(parent,i+1)
          i=parent[i]
        end
      end
      if assigned > 0
        out << [h,assigned]
        remaining -= assigned
        break if remaining == 0
      end
    end
    out << [floor,remaining] if remaining > 0
    out.reverse
  end
end
