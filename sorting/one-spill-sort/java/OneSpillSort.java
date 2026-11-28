package research.algorithms.sorting;

import java.util.Arrays;

/** In-place ascending unsigned order on all 64-bit patterns, including duplicates. */
public final class OneSpillSort {
  private OneSpillSort() {}

  public static String sort(long[] values) {
    final int n = values.length;
    if (n < 2) return "trivial";

    long lo = values[0], hi = lo;
    for (long value : values) {
      if (Long.compareUnsigned(value, lo) < 0) lo = value;
      if (Long.compareUnsigned(value, hi) > 0) hi = value;
    }
    // The bit pattern of hi-lo is the exact unsigned range.
    int shift = 64 - Long.numberOfLeadingZeros(Long.divideUnsigned(hi - lo, n));
    long first = lo >>> shift;
    long last = (hi >>> shift) - first;
    if (last != n - 1L) {
      fallback(values);
      return "range_fallback";
    }
    byte[] occupied = new byte[n];
    long[] placed = new long[n];
    int pairSlot = -1;
    long extra = 0;
    for (long value : values) {
      int j = (int) ((value >>> shift) - first);
      if (occupied[j] != 0) {
        if (pairSlot < 0) {
          pairSlot = j;
          extra = value;
          continue;
        }
        fallback(values);
        return "collision_fallback";
      }
      occupied[j] = 1;
      placed[j] = value;
    }
    if (pairSlot >= 0) {
      int hole = 0;
      while (occupied[hole] != 0) ++hole;
      long resident = placed[pairSlot];
      boolean residentFirst = Long.compareUnsigned(resident, extra) <= 0;
      int firstEvent = Math.min(hole, pairSlot);
      int lastEvent = Math.max(hole, pairSlot);
      System.arraycopy(placed, 0, values, 0, firstEvent);
      int out = firstEvent;
      if (firstEvent == pairSlot) {
        values[out++] = residentFirst ? resident : extra;
        values[out++] = residentFirst ? extra : resident;
      }
      int middle = lastEvent - firstEvent - 1;
      System.arraycopy(placed, firstEvent + 1, values, out, middle);
      out += middle;
      if (lastEvent == pairSlot) {
        values[out++] = residentFirst ? resident : extra;
        values[out++] = residentFirst ? extra : resident;
      }
      System.arraycopy(placed, lastEvent + 1, values, out, n - lastEvent - 1);
      return "repaired";
    }
    System.arraycopy(placed, 0, values, 0, n);
    return "placed";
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
