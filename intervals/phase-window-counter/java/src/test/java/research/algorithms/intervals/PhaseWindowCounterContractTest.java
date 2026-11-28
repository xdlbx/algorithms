package research.algorithms.intervals;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.util.Arrays;
import java.util.Random;
import org.junit.jupiter.api.Test;

class PhaseWindowCounterContractTest {
  @Test
  void countsUnsignedWidthsAndPreservesInput() {
    long[] keys = {-64L, -1L};
    assertEquals(63L, PhaseWindowCounter.count(keys, -1L, 1));
    assertArrayEquals(new long[] {-64L, -1L}, keys);
    assertEquals(-1L, PhaseWindowCounter.count(new long[0], -1L, 1));
    assertEquals(0L, PhaseWindowCounter.count(new long[] {5, 5, 5}, 65, 2));
    assertEquals(0L, PhaseWindowCounter.count(new long[] {0, 80, 4293, 4373, 10000}, 4093, 1));
  }

  @Test
  void matchesDirectOccupancyForEverySmallFourKeyInput() {
    for (int code = 0; code < 256; code++) {
      long[] keys = new long[4];
      for (int i = 0; i < 4; i++) keys[i] = (code >> (2 * i)) & 3;
      Arrays.sort(keys);
      for (int width = 1; width <= 10; width++) {
        for (int cap = 1; cap <= 4; cap++) {
          int expected = 0;
          for (int phase = 0; phase < width; phase++) {
            int longest = 0, run = 0;
            long previous = Long.MIN_VALUE;
            for (long key : keys) {
              long bucket = Math.floorDiv(key - phase, width);
              run = bucket == previous ? run + 1 : 1;
              longest = Math.max(longest, run);
              previous = bucket;
            }
            if (longest <= cap) expected++;
          }
          assertEquals(expected, PhaseWindowCounter.count(keys, width, cap));
        }
      }
    }
  }

  @Test
  void checksBroadWrappingAndClippedIntervalsAgainstOccupancy() {
    Random random = new Random(20261127L);
    for (int width : new int[] {63, 64, 65, 127, 257, 511}) {
      for (int trial = 0; trial < 300; trial++) {
        long[] keys = new long[2 + random.nextInt(12)];
        keys[0] = random.nextInt(3 * width);
        for (int i = 1; i < keys.length; i++) {
          keys[i] = keys[i - 1] + width / 2 + random.nextInt(width);
        }
        int cap = 1 + random.nextInt(2);
        int expected = 0;
        for (int phase = 0; phase < width; phase++) {
          int run = 0, maximum = 0;
          long previous = Long.MIN_VALUE;
          for (long key : keys) {
            long bucket = Math.floorDiv(key - phase, width);
            run = bucket == previous ? run + 1 : 1;
            maximum = Math.max(maximum, run);
            previous = bucket;
          }
          if (maximum <= cap) expected++;
        }
        assertEquals(expected, PhaseWindowCounter.count(keys, width, cap));
      }
    }
  }

  @Test
  void rejectsZeroWidthAndNonpositiveCapacity() {
    assertThrows(IllegalArgumentException.class, () -> PhaseWindowCounter.count(new long[0], 0, 1));
    assertThrows(IllegalArgumentException.class, () -> PhaseWindowCounter.count(new long[0], 1, 0));
  }
}
