import java.util.Arrays;
import java.util.TreeSet;
import research.algorithms.intervals.AnchorMaskCounter;

public final class AnchorMaskCounterTest {
  private static int checked;

  // Recount actual bins throughout each constant-occupancy phase segment.
  static long occupancy(long[] keys, long w, int c) {
    TreeSet<Long> events = new TreeSet<>(Long::compareUnsigned);
    events.add(0L);
    events.add(w);
    for (long x : keys) events.add(Long.remainderUnsigned(x, w) + 1);
    long answer = 0, phase = 0;
    for (long stop : events) {
      boolean valid = true;
      int run = 0;
      long previous = 0;
      for (long x : keys) {
        long bin = Long.compareUnsigned(x, phase) < 0 ? -1L : Long.divideUnsigned(x - phase, w);
        run = run != 0 && bin == previous ? run + 1 : 1;
        previous = bin;
        if (run > c) {
          valid = false;
          break;
        }
      }
      if (valid) answer += stop - phase;
      phase = stop;
    }
    return answer;
  }

  static void check(long[] keys, long w, int c) {
    long[] before = keys.clone();
    if (AnchorMaskCounter.count(keys, w, c) != occupancy(keys, w, c)
        || !Arrays.equals(keys, before))
      throw new AssertionError(
          Arrays.toString(keys) + " / " + Long.toUnsignedString(w) + " / " + c);
    ++checked;
  }

  public static void main(String[] args) {
    long[] widths = {1, 2, 63, 64, 65, 66, 127, 257, Long.MAX_VALUE, Long.MIN_VALUE, -2L, -1L};
    for (int mask = 0; mask < 256; ++mask) {
      long[] keys = new long[4];
      for (int j = 0; j < 4; ++j) keys[j] = (mask >> (2 * j)) & 3;
      Arrays.sort(keys);
      for (int w = 1; w <= 10; ++w) for (int c = 1; c <= 4; ++c) check(keys, w, c);
    }
    for (long w : widths) {
      for (int i = 0; i < 180; ++i) {
        long base = new long[] {0L, Long.MIN_VALUE - 500, -1L - 2048}[i % 3];
        long[] keys = new long[i % 13];
        for (int j = 0; j < keys.length; ++j) keys[j] = (j * j * 73 + i * j * 31 + i) % 1500;
        Arrays.sort(keys);
        for (int j = 0; j < keys.length; ++j) keys[j] += base;
        check(keys, w, 1 + i % 5);
      }
      for (long g : new long[] {0, 1, 63, 64, 65})
        for (int c : new int[] {1, 2}) {
          check(new long[] {-1L - g, -1L}, w, c);
          check(new long[] {81, 150, 150 + g, 345, 540}, w, c);
          check(new long[] {0, 0, g, Long.MIN_VALUE, -1L}, w, c);
        }
    }
    for (int[] invalid : new int[][] {{0, 1}, {1, 0}}) {
      try {
        AnchorMaskCounter.count(new long[0], invalid[0], invalid[1]);
      } catch (IllegalArgumentException expected) {
        continue;
      }
      throw new AssertionError("invalid parameters");
    }
    System.out.println(checked + " occupancy comparisons passed");
  }
}
