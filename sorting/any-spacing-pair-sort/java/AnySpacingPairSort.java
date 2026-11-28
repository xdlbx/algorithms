package research.algorithms.sorting;

import java.util.Arrays;

/** In-place ascending unsigned order on all 64-bit patterns, including duplicates. */
public final class AnySpacingPairSort {
  private AnySpacingPairSort() {}

  public static String sort(long[] values) {
    final int n = values.length;
    if (n < 2) return "trivial";

    long lo = values[0], hi = lo;
    for (long value : values) {
      if (Long.compareUnsigned(value, lo) < 0) lo = value;
      if (Long.compareUnsigned(value, hi) > 0) hi = value;
    }
    // The bit pattern of hi-lo is the exact unsigned range.
    int shift = 63 - Long.numberOfLeadingZeros(Long.divideUnsigned(hi - lo, n) + 1);
    long first = lo >>> shift;
    long last = (hi >>> shift) - first;
    // Large legal inputs can induce more logical bins than one Java array permits.
    if (last >= Integer.MAX_VALUE - 8L) return segmented(values, shift, first, last);
    int bins = (int) last + 1;
    byte[] occupancy = new byte[bins];
    long[] lower = new long[bins], upper = new long[bins];
    boolean paired = false;
    for (long value : values) {
      int j = (int) ((value >>> shift) - first);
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

  private static String segmented(long[] values, int shift, long first, long last) {
    final int blockShift = 24, block = 1 << blockShift, mask = block - 1;
    int blocks = (int) (last >>> blockShift) + 1;
    byte[][] counts = new byte[blocks][];
    long[][] lower = new long[blocks][], upper = new long[blocks][];
    boolean paired = false;
    for (long value : values) {
      long j = (value >>> shift) - first;
      int b = (int) (j >>> blockShift), offset = (int) j & mask;
      if (counts[b] == null) {
        int length = (int) Math.min(block, last + 1 - ((long) b << blockShift));
        counts[b] = new byte[length];
        lower[b] = new long[length];
        upper[b] = new long[length];
      }
      if (counts[b][offset] == 0) {
        lower[b][offset] = value;
        counts[b][offset] = 1;
      } else if (counts[b][offset] == 1) {
        long previous = lower[b][offset];
        boolean firstLower = Long.compareUnsigned(previous, value) <= 0;
        lower[b][offset] = firstLower ? previous : value;
        upper[b][offset] = firstLower ? value : previous;
        counts[b][offset] = 2;
        paired = true;
      } else {
        fallback(values);
        return "collision_fallback";
      }
    }
    int out = 0;
    for (int b = 0; b < blocks; ++b) {
      if (counts[b] == null) continue;
      for (int i = 0; i < counts[b].length; ++i) {
        if (counts[b][i] != 0) values[out++] = lower[b][i];
        if (counts[b][i] == 2) values[out++] = upper[b][i];
      }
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
    // Exercise the segmented storage kernel on a small table without a multi-gigabyte allocation.
    long[] two = {8, 0, 9, 24};
    if (!segmented(two, 3, 0, 3).equals("pairs") || !Arrays.equals(two, new long[] {0, 8, 9, 24}))
      throw new AssertionError("segmented pair order");
    long[] triple = {9, 8, 24, 8};
    if (!segmented(triple, 3, 0, 3).equals("collision_fallback")
        || !Arrays.equals(triple, new long[] {8, 8, 9, 24}))
      throw new AssertionError("segmented collision fallback");
    long[] values = {-1L, 0, Long.MIN_VALUE, Long.MAX_VALUE, 0};
    sort(values);
    if (!Arrays.equals(values, new long[] {0, 0, Long.MAX_VALUE, Long.MIN_VALUE, -1L}))
      throw new AssertionError("unsigned order");
  }
}
