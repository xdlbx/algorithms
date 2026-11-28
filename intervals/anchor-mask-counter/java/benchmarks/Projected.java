import java.util.Arrays;

/** Matched short-arc anchor, with clipped intervals and projected difference events. */
public final class Projected {
  private Projected() {}

  private static int cmp(long a, long b) {
    return Long.compareUnsigned(a, b);
  }

  private static long after(long x, long w) {
    long r = Long.remainderUnsigned(x, w);
    return r == w - 1 ? 0 : r + 1;
  }

  private static long rotate(long r, long anchor, long w) {
    return cmp(r, anchor) >= 0 ? r - anchor : w - (anchor - r);
  }

  private record Span(long lo, long hi) {}

  private static long min(long a, long b) {
    return cmp(a, b) <= 0 ? a : b;
  }

  private static long max(long a, long b) {
    return cmp(a, b) >= 0 ? a : b;
  }

  @FunctionalInterface
  public interface Solver {
    long count(long[] keys, long w, int c, long anchor, int length);
  }

  public static long dispatch(long[] sorted, long w, int c, Solver solver) {
    if (w == 0 || c <= 0)
      throw new IllegalArgumentException("positive width and capacity required");
    int k = sorted.length - c;
    if (k <= 0) return w;
    if (cmp(w, 64) <= 0) return solver.count(sorted, w, c, 0, (int) w);
    long left = 0, right = w - 1;
    int wraps = 0;
    for (int i = 0; i < k; ++i) {
      long x = sorted[i], y = sorted[i + c], gap = y - x;
      if (cmp(gap, w) >= 0) continue;
      if (gap == 0) return 0;
      long a = after(x, w);
      if (cmp(gap, 64) <= 0) return solver.count(sorted, w, c, a, (int) gap);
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

  public static long count(long[] keys, long w, int c) {
    return dispatch(keys, w, c, Projected::region);
  }

  private static long region(long[] keys, long w, int c, long anchor, int length) {
    int windows = keys.length - c;
    long left = 0, right = length - 1;
    int[] delta = null;
    for (int i = 0; i < windows; ++i) {
      long x = keys[i], y = keys[i + c], gap = y - x;
      if (cmp(gap, w) >= 0) continue;
      if (gap == 0) return 0;
      long a = rotate(after(x, w), anchor, w), b = rotate(Long.remainderUnsigned(y, w), anchor, w);
      if (cmp(a, b) <= 0) {
        if (cmp(a, left) > 0) left = a;
        if (cmp(b, right) < 0) right = b;
        if (cmp(left, right) > 0) return 0;
      } else if (cmp(b, right) < 0 && cmp(left, a) < 0) {
        if (cmp(b, left) < 0) {
          if (cmp(a, right) > 0) return 0;
          left = a;
        } else if (cmp(a, right) > 0) {
          right = b;
        } else if (b + 1 < a) {
          // Here a and b lie in [0,63]; signed indices and comparisons are safe.
          if (delta == null) delta = new int[(int) length + 1];
          ++delta[(int) b + 1];
          --delta[(int) a];
        }
      }
    }
    if (delta == null) return right - left + 1;
    int live = 0, cover = 0;
    for (int j = 0; j <= right; ++j) {
      cover += delta[j];
      if (j >= left && cover == 0) ++live;
    }
    return live;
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
}
