package research.algorithms.sorting;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;

import java.util.Arrays;
import org.junit.jupiter.api.Test;

class AnySpacingPairSortContractTest {
  @Test
  void sortsAllUnsignedBoundaryInputsUpToLengthFour() {
    long[] alphabet = {0, 1, Long.MAX_VALUE, Long.MIN_VALUE, -2L, -1L};
    for (int length = 0; length <= 4; length++) {
      int cases = (int) Math.pow(alphabet.length, length);
      for (int code = 0; code < cases; code++) {
        long[] keys = new long[length];
        Long[] expected = new Long[length];
        int digits = code;
        for (int i = 0; i < length; i++) {
          expected[i] = keys[i] = alphabet[digits % alphabet.length];
          digits /= alphabet.length;
        }
        Arrays.sort(expected, Long::compareUnsigned);
        AnySpacingPairSort.sort(keys);
        for (int i = 0; i < length; i++) assertEquals(expected[i].longValue(), keys[i]);
      }
    }
  }

  @Test
  void handlesEmptyInputAndUnchangedLength() {
    assertEquals("trivial", AnySpacingPairSort.sort(new long[0]));
    long[] duplicates = {-1L, 8L, 0L, 8L};
    AnySpacingPairSort.sort(duplicates);
    assertArrayEquals(new long[] {0L, 8L, 8L, -1L}, duplicates);
  }

  @Test
  void runsTheSmallSegmentedPlacementRegression() {
    AnySpacingPairSort.main(new String[0]);
  }
}
