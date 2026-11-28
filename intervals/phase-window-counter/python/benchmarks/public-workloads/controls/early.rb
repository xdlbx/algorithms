module EarlyProof
  def self.count(xs, w, c)
    n = xs.length
    unrestricted = true
    i = 0
    while i < n - c
      return 0 if i + 2*c < n && xs[i+2*c] - xs[i] <= w
      unrestricted = false if xs[i+c] - xs[i] < w
      i += 1
    end
    unrestricted ? w : PhaseWindowCounter.count(xs,w,c)
  end
end
module EarlyProof
  def self.separated(xs,w,c)
    i=0
    while i<xs.length-c
      return PhaseWindowCounter.count(xs,w,c) if xs[i+c]-xs[i]<w
      i+=1
    end
    w
  end
  def self.crowded(xs,w,c)
    i=0
    while i<xs.length-2*c
      return 0 if xs[i+2*c]-xs[i]<=w
      i+=1
    end
    PhaseWindowCounter.count(xs,w,c)
  end
end
