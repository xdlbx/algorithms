package research.algorithms.intervals;

import java.util.Arrays;

/** Counts grid phases satisfying an occupancy cap on ascending unsigned 64-bit keys. */
public final class CadenceFoldCounter {
  private CadenceFoldCounter() {}

  private static int compare(long left, long right) {
    return Long.compareUnsigned(left, right);
  }

  private static long remainder(long key, long width) {
    return Long.remainderUnsigned(key, width);
  }

  // Trim excluded prefixes and suffixes immediately. Merge interior holes when counting.
  private static final class Exclusions {
    final long width;
    long left, right, firstAnchor, firstDeficit;
    boolean multiple, empty;
    long[] beginnings, ends;
    int count;

    Exclusions(long width) {
      this.width = width;
      right = width - 1;
    }

    boolean add(long anchor, long size) {
      if (firstDeficit == 0 && !multiple) {
        firstAnchor = anchor;
        firstDeficit = size;
        return true;
      }
      if (!multiple) {
        multiple = true;
        removeArc(firstAnchor, firstDeficit);
      }
      removeArc(anchor, size);
      return !empty;
    }

    void removeArc(long anchor, long size) {
      long end = remainder(anchor, width), after = end + 1;
      if (compare(size, after) <= 0) removeLinear(after - size, end);
      else {
        removeLinear(0, end);
        if (!empty) removeLinear(width - (size - after), width - 1);
      }
    }

    void removeLinear(long first, long last) {
      if (empty || compare(last, left) < 0 || compare(first, right) > 0) return;
      if (compare(first, left) <= 0) {
        if (compare(last, right) >= 0) empty = true;
        else left = last + 1;
      } else if (compare(last, right) >= 0) right = first - 1;
      else {
        if (beginnings == null) {
          beginnings = new long[8];
          ends = new long[8];
        } else if (count == beginnings.length) {
          beginnings = Arrays.copyOf(beginnings, count * 2);
          ends = Arrays.copyOf(ends, count * 2);
        }
        beginnings[count] = first ^ Long.MIN_VALUE;
        ends[count] = last ^ Long.MIN_VALUE;
        count++;
      }
    }

    long remaining() {
      if (!multiple) return width - firstDeficit;
      if (empty) return 0;
      if (count == 0) return right - left + 1;
      Arrays.sort(beginnings, 0, count);
      Arrays.sort(ends, 0, count);
      int index = 0, endIndex = 0, depth = 0;
      long covered = 0, begin = 0;
      while (index < count || endIndex < count) {
        if (index < count && (endIndex == count || beginnings[index] <= ends[endIndex])) {
          long first = beginnings[index++] ^ Long.MIN_VALUE;
          if (depth++ == 0) begin = compare(first, left) < 0 ? left : first;
        } else {
          long last = ends[endIndex++] ^ Long.MIN_VALUE;
          if (--depth == 0) {
            long end = compare(last, right) > 0 ? right : last;
            if (compare(begin, end) <= 0) covered += end - begin + 1;
          }
        }
      }
      return right - left + 1 - covered;
    }
  }

  /** Input must be ascending in unsigned order. The result is an unsigned word. */
  public static long count(long[] keys, long width, int capacity) {
    if (width == 0 || capacity <= 0)
      throw new IllegalArgumentException("positive width and capacity required");
    int length = keys.length;
    if (length <= capacity) return width;
    Exclusions excluded = new Exclusions(width);
    int chains = Math.min(capacity, length - capacity);
    for (int chain = 0; chain < chains; chain++) {
      long begin = keys[chain], deficit = 0;
      for (int index = chain; index < length - capacity; index += capacity) {
        long y = keys[index + capacity], gap = y - keys[index];
        if (compare(gap, width) <= 0) {
          // This comparison detects a full-circle deficit without unsigned addition overflow.
          if (compare(gap, deficit) <= 0) return 0;
          deficit += width - gap;
        } else {
          if (deficit != 0 && !excluded.add(begin, deficit)) return 0;
          begin = y;
          deficit = 0;
        }
      }
      if (deficit != 0 && !excluded.add(begin, deficit)) return 0;
    }
    return excluded.remaining();
  }
}
