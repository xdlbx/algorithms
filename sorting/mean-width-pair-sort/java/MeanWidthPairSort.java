package research.algorithms.sorting;

import java.util.Arrays;

/** In-place ascending unsigned order on all 64-bit patterns, including duplicates. */
public final class MeanWidthPairSort {
  private MeanWidthPairSort() {}

  public static String sort(long[] values) {
    final int n = values.length;
    if (n < 2) return "trivial";

    long lo = values[0], hi = lo;
    for (long value : values) {
      if (Long.compareUnsigned(value, lo) < 0) lo = value;
      if (Long.compareUnsigned(value, hi) > 0) hi = value;
    }
    // The bit pattern of hi-lo is the exact unsigned range.
    long width = Long.divideUnsigned(hi - lo, n) + 1;
    long last = Long.divideUnsigned(hi - lo, width);
    // The mean-width quotient yields at most n bins.
    int bins = (int) last + 1;
    byte[] occupancy = new byte[bins];
    long[] lower = new long[bins], upper = new long[bins];
    boolean paired = false;
    for (long value : values) {
      int j = (int) Long.divideUnsigned(value - lo, width);
      switch (occupancy[j]) {
        case 0 -> {
          lower[j] = value;
          occupancy[j] = 1;
        }
        case 1 -> {
          long prev = lower[j];
          if (Long.compareUnsigned(value, prev) < 0) {
            lower[j] = value;
            upper[j] = prev;
          } else {
            upper[j] = value;
          }
          occupancy[j] = 2;
          paired = true;
        }
        default -> {
          fallback(values);
          return "collision_fallback";
        }
      }
    }
    int out = 0;
    for (int j = 0; j < bins; ++j) {
      if (occupancy[j] != 0) values[out++] = lower[j];
      if (occupancy[j] == 2) values[out++] = upper[j];
    }
    return paired ? "pairs" : "placed";
  }

  private static void fallback(long[] values) {
    for (int i = 0; i < values.length; ++i) values[i] ^= Long.MIN_VALUE;
    Arrays.sort(values);
    for (int i = 0; i < values.length; ++i) values[i] ^= Long.MIN_VALUE;
  }

  /** Standalone unsigned-word smoke test. The shared harness adds route and randomized tests. */
  public static void main(String[] args) {
    long[] values = {-1L, 0, Long.MIN_VALUE, Long.MAX_VALUE, 0};
    sort(values);
    if (!Arrays.equals(values, new long[] {0, 0, Long.MAX_VALUE, Long.MIN_VALUE, -1L}))
      throw new AssertionError("unsigned order");
  }
}
