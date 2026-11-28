import research.algorithms.intervals.PhaseWindowCounter;
final class EarlyProof {
  static long count(long[] xs, long w, int c) {
    int n = xs.length;
    boolean unrestricted = true;
    for (int i = 0; i < n - c; i++) {
      if (c <= (n - 1 - i) / 2 &&
          Long.compareUnsigned(xs[i + 2 * c] - xs[i], w) <= 0)
        return 0;
      if (Long.compareUnsigned(xs[i + c] - xs[i], w) < 0)
        unrestricted = false;
    }
    return unrestricted ? w : PhaseWindowCounter.count(xs, w, c);
  }
  static long separated(long[] xs, long w, int c) {
    int limit = xs.length - c;
    for (int i = 0; i < limit; i++)
      if (Long.compareUnsigned(xs[i + c] - xs[i], w) < 0)
        return PhaseWindowCounter.count(xs, w, c);
    return w;
  }
  static long crowded(long[] xs, long w, int c) {
    if (c <= (xs.length - 1) / 2)
      for (int i = 0; i < xs.length - 2 * c; i++)
        if (Long.compareUnsigned(xs[i + 2 * c] - xs[i], w) <= 0)
          return 0;
    return PhaseWindowCounter.count(xs, w, c);
  }
}
