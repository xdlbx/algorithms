package research.algorithms.intervals;

import static org.junit.jupiter.api.Assertions.*;

import java.util.Arrays;
import java.util.Random;
import java.util.TreeMap;
import org.junit.jupiter.api.Test;

final class PeakPairProfileTest {
  static long[] direct(long[] keys, int width) {
    var counts = new TreeMap<Integer, Long>();
    for (int p = 0; p < width; ++p) {
      boolean oldNegative = false;
      long old = 0;
      int run = 0, peak = 0;
      for (long x : keys) {
        boolean negative = Long.compareUnsigned(x, p) < 0;
        long bin = negative ? 0 : Long.divideUnsigned(x - p, width);
        run = run > 0 && negative == oldNegative && bin == old ? run + 1 : 1;
        peak = Math.max(peak, run);
        old = bin;
        oldNegative = negative;
      }
      counts.merge(peak, 1L, Long::sum);
    }
    long[] expected = new long[counts.size() * 2];
    int j = 0;
    for (var e : counts.entrySet()) {
      expected[j++] = e.getKey();
      expected[j++] = e.getValue();
    }
    return expected;
  }

  static void verify(long[] keys, int width) {
    long[] expected = direct(keys, width);
    assertArrayEquals(expected, PeakPairProfile.profile(keys, width));
  }

  @Test
  void exhaustiveAndRandom() {
    for (int n = 0; n <= 6; n++)
      for (int code = 0; code < (1 << (2 * n)); code++) {
        long[] x = new long[n];
        for (int i = 0; i < n; i++) x[i] = (code >>> (2 * i)) & 3;
        Arrays.sort(x);
        if (code % 2 != 0) for (int i = 0; i < n; i++) x[i] += -4L;
        for (int w = 1; w <= 9; w++) verify(x, w);
      }
    Random r = new Random(973);
    for (int m = 0; m < 2000; m++) {
      long[] x = new long[r.nextInt(80)];
      for (int i = 0; i < x.length; i++) x[i] = r.nextInt(600);
      Arrays.sort(x);
      verify(x, 1 + r.nextInt(96));
    }
  }

  @Test
  void boundariesAndMillionKeys() {
    assertArrayEquals(new long[] {0, -1L}, PeakPairProfile.profile(new long[0], -1L));
    for (long[] x : new long[][] {{0, 1}, {-2L, -1L}})
      assertArrayEquals(new long[] {1, 1, 2, -2L}, PeakPairProfile.profile(x, -1L));
    long[] many = new long[1 << 20];
    Arrays.fill(many, 123L);
    assertArrayEquals(new long[] {many.length, 37}, PeakPairProfile.profile(many, 37));
    assertThrows(IllegalArgumentException.class, () -> PeakPairProfile.profile(new long[0], 0));
  }
}
