package research.algorithms.intervals;

import java.util.Arrays;

/** Input must be sorted in ascending unsigned order. Width and return value are unsigned words. */
public final class AnchorMaskCounter {
  private AnchorMaskCounter() {}

  private record Span(long lo, long hi) {}

  static int cmp(long a, long b) {
    return Long.compareUnsigned(a, b);
  }

  static long min(long a, long b) {
    return cmp(a, b) <= 0 ? a : b;
  }

  static long max(long a, long b) {
    return cmp(a, b) >= 0 ? a : b;
  }

  static long after(long x, long width) {
    long residue = Long.remainderUnsigned(x, width);
    return residue == width - 1 ? 0 : residue + 1;
  }

  static void validate(long w, int c) {
    if (w == 0 || c <= 0)
      throw new IllegalArgumentException("positive width and capacity required");
  }

  public static long count(long[] sorted, long w, int c) {
    validate(w, c);
    int k = sorted.length - c;
    if (k <= 0) return w;
    if (cmp(w, 64) <= 0) return word(sorted, w, c, 0, (int) w, k);
    long left = 0, right = w - 1;
    int wraps = 0;
    for (int i = 0; i < k; ++i) {
      long x = sorted[i], y = sorted[i + c], gap = y - x;
      if (cmp(gap, w) >= 0) continue;
      if (gap == 0) return 0;
      long a = after(x, w);
      if (cmp(gap, 64) <= 0) return word(sorted, w, c, a, (int) gap, k);
      long b = Long.remainderUnsigned(y, w);
      if (cmp(a, b) <= 0) {
        left = max(left, a);
        right = min(right, b);
        if (cmp(left, right) > 0) return 0;
      } else {
        ++wraps;
      }
    }
    if (wraps == 0) return right - left + 1;
    return finishExclusions(sorted, w, c, k, left, right, wraps);
  }

  private static long word(long[] sorted, long w, int c, long anchor, int d, int k) {
    long bits = prefix(d);
    for (int i = 0; i < k; ++i) {
      long x = sorted[i], y = sorted[i + c], gap = y - x;
      if (cmp(gap, w) >= 0) continue;
      if (gap == 0) return 0;
      long a = rotate(after(x, w), anchor, w), b = rotate(Long.remainderUnsigned(y, w), anchor, w);
      long below = prefix(min(a, d)), through = prefix(min(b + 1, d));
      bits &= cmp(a, b) <= 0 ? through & ~below : through | ~below;
      if (bits == 0) return 0;
    }
    return Long.bitCount(bits);
  }

  private static long rotate(long residue, long anchor, long width) {
    return cmp(residue, anchor) >= 0 ? residue - anchor : width - (anchor - residue);
  }

  private static long prefix(long n) {
    return n == 64 ? -1L : (1L << n) - 1;
  }

  private static long finishExclusions(
      long[] sorted, long w, int c, int k, long left, long right, int wraps) {
    long window = right - left + 1;
    Span[] exclusions = new Span[wraps];
    int m = 0;
    for (int i = 0; i < k; ++i) {
      long x = sorted[i], y = sorted[i + c];
      if (cmp(y - x, w) >= 0) continue;
      long a = after(x, w), b = Long.remainderUnsigned(y, w);
      if (cmp(a, b) > 0) {
        long lo = max(left, b + 1), hi = min(right, a - 1);
        if (cmp(lo, hi) <= 0) exclusions[m++] = new Span(lo, hi);
      }
    }
    if (m == 0) return window;
    Arrays.sort(exclusions, 0, m, (a, b) -> cmp(a.lo, b.lo));
    long lo = exclusions[0].lo, hi = exclusions[0].hi, removed = 0;
    for (int j = 1; j < m; ++j) {
      var span = exclusions[j];
      if (cmp(span.lo, hi) <= 0) hi = max(hi, span.hi);
      else {
        removed += hi - lo + 1;
        lo = span.lo;
        hi = span.hi;
      }
    }
    return window - removed - (hi - lo + 1);
  }

  public static void main(String[] args) {
    if (count(new long[] {0, 1}, -1L, 1) != 1 || count(new long[] {-1L}, -1L, 1) != -1L)
      throw new AssertionError("unsigned boundary");
  }
}
