package research.algorithms.intervals;

import java.util.ArrayList;
import java.util.Arrays;

/** Measures how peak fixed-width occupancy varies across all integer clock origins. */
public final class PeakPairProfile {
  private PeakPairProfile() {}

  // Canonical sparse pairs are stored as [level0,count0,level1,count1,...].
  private record Bucket(int first, int last, long origin) {
    int size() {
      return last - first;
    }
  }

  private record Adjacent(Bucket left, Bucket right) {
    int size() {
      return left.size() + right.size();
    }
  }

  private static final Bucket EMPTY = new Bucket(0, 0, 0);

  private static int compare(long left, long right) {
    return Long.compareUnsigned(left, right);
  }

  private static long saturatingAdd(long value, long offset) {
    return compare(value, -1L - offset) > 0 ? -1L : value + offset;
  }

  private static int bound(long[] keys, long value, boolean afterEqual) {
    int first = 0, last = keys.length;
    while (first < last) {
      int middle = (first + last) >>> 1;
      int ordering = compare(keys[middle], value);
      if (ordering < 0 || afterEqual && ordering == 0) first = middle + 1;
      else last = middle;
    }
    return first;
  }

  private static Bucket group(long[] keys, long origin, long width) {
    return new Bucket(
        bound(keys, origin, false), bound(keys, saturatingAdd(origin, width - 1), true), origin);
  }

  private static long origin(long key, long width) {
    return key - Long.remainderUnsigned(key, width);
  }

  private static long[] compact(long[] counts) {
    int count = 0;
    for (long v : counts) if (v != 0) ++count;
    long[] pairs = new long[count * 2];
    int next = 0;
    for (int peak = 0; peak < counts.length; peak++)
      if (counts[peak] != 0) {
        pairs[next++] = peak;
        pairs[next++] = counts[peak];
      }
    return pairs;
  }

  private interface Change {
    void set(long position, int height);
  }

  private static void contributions(
      long[] keys, long width, Adjacent pair, int floor, Change change) {
    Bucket left = pair.left, right = pair.right;
    int i = left.first, j = right.first, height = left.size(), old = Math.max(floor, height);
    change.set(0, old);
    while (i < left.last || j < right.last) {
      long first = i == left.last ? width : keys[i] - left.origin,
          last = j == right.last ? width : keys[j] - right.origin,
          eventResidue = compare(first, last) < 0 ? first : last;
      if (eventResidue == width - 1) break;
      if (first == eventResidue)
        do {
          --height;
          ++i;
        } while (i < left.last && keys[i] - left.origin == eventResidue);
      if (last == eventResidue)
        do {
          ++height;
          ++j;
        } while (j < right.last && keys[j] - right.origin == eventResidue);
      int now = Math.max(floor, height);
      if (now != old) {
        change.set(eventResidue + 1, now);
        old = now;
      }
    }
  }

  private static final class Events {
    long[] position = new long[8];
    int[] pairIndex = new int[8], heights = new int[8];
    int used = 0;

    void add(long phase, int i, int height) {
      if (used == position.length) {
        position = Arrays.copyOf(position, used * 2);
        pairIndex = Arrays.copyOf(pairIndex, used * 2);
        heights = Arrays.copyOf(heights, used * 2);
      }
      position[used] = phase;
      pairIndex[used] = i;
      heights[used++] = height;
    }

    long[] order(long width) {
      long[] permutation = new long[used];
      if (compare(width, Integer.MAX_VALUE) <= 0) {
        for (int i = 0; i < permutation.length; i++)
          permutation[i] = position[i] << 32 | (i & 0xffffffffL);
        Arrays.sort(permutation);
        return permutation;
      }
      Integer[] indices = new Integer[used];
      for (int i = 0; i < used; i++) indices[i] = i;
      Arrays.sort(indices, (left, right) -> compare(position[left], position[right]));
      for (int i = 0; i < used; i++) permutation[i] = indices[i];
      return permutation;
    }
  }

  // For a bounded phase space use direct range maxima. Otherwise sweep sorted changes.
  private static long[] aggregate(long[] keys, long width, ArrayList<Adjacent> pairs, int floor) {
    if (pairs.isEmpty()) return new long[] {floor, width};
    int bound = floor;
    for (Adjacent pair : pairs) bound = Math.max(bound, pair.size());
    long[] hist = new long[bound + 1];
    if (compare(width, 2048) <= 0
        && (width <= 64 || pairs.size() * width <= 8 * (keys.length + width))) {
      int[] phases = new int[(int) width];
      Arrays.fill(phases, floor);
      final class Paint implements Change {
        int previous, height;

        public void set(long next, int nextHeight) {
          if (height > floor)
            for (int i = previous; i < (int) next; i++) phases[i] = Math.max(phases[i], height);
          previous = (int) next;
          height = nextHeight;
        }
      }
      Paint paint = new Paint();
      for (Adjacent pair : pairs) {
        paint.previous = 0;
        paint.height = floor;
        contributions(keys, width, pair, floor, paint);
        paint.set(width, floor);
      }
      for (int height : phases) hist[height]++;
      return compact(hist);
    }
    Events events = new Events();
    int[] levels = new int[pairs.size()], frequency = new int[bound + 1];
    int top = floor;
    for (int j = 0; j < levels.length; j++) {
      final int pairIndex = j;
      contributions(
          keys,
          width,
          pairs.get(j),
          floor,
          (phase, height) -> {
            if (phase == 0) levels[pairIndex] = height;
            else events.add(phase, pairIndex, height);
          });
      frequency[levels[j]]++;
      top = Math.max(top, levels[j]);
    }
    long[] order = events.order(width);
    long previous = 0;
    for (int i = 0; i < order.length; ) {
      long phase = events.position[(int) order[i]];
      hist[top] += phase - previous;
      do {
        int k = (int) order[i++], idx = events.pairIndex[k], height = events.heights[k];
        frequency[levels[idx]]--;
        frequency[height]++;
        levels[idx] = height;
        top = Math.max(top, height);
      } while (i < order.length && events.position[(int) order[i]] == phase);
      while (top > floor && frequency[top] == 0) --top;
      previous = phase;
    }
    hist[top] += width - previous;
    return compact(hist);
  }

  private static int sampleFloor(long[] keys, long width) {
    int floor = 1, samples = Math.min(33, keys.length);
    for (int j = 0; j < samples; j++) {
      int i = (int) ((long) j * (keys.length - 1) / Math.max(1, samples - 1));
      long v = keys[i], last = origin(v, width);
      int ln = group(keys, last, width).size();
      int first = bound(keys, v, false), height = bound(keys, v, true);
      floor = Math.max(floor, Math.max((ln >>> 1) + (ln & 1), height - first));
      ln = bound(keys, saturatingAdd(v, width - 1), true) - first;
      floor = Math.max(floor, (ln >>> 1) + (ln & 1));
    }
    return floor;
  }

  /**
   * Returns consecutive (peak, phase-count) words in ascending peak order. Input is unsigned and
   * nondecreasing.
   */
  public static long[] profile(long[] keys, long width) {
    if (width == 0) throw new IllegalArgumentException("positive width required");
    if (keys.length == 0) return new long[] {0, width};
    int floor = sampleFloor(keys, width);
    var pairs = new ArrayList<Adjacent>();
    long previousOrigin = 0, previousEnd = 0;
    boolean seen = false;
    // Every run of floor+1 consecutive keys contains one of the sampled ranks.
    for (long index = floor; index < keys.length; index += (long) floor + 1) {
      long x = keys[(int) index];
      if (seen && compare(x, previousEnd) <= 0) continue;
      long base = origin(x, width);
      Bucket here = group(keys, base, width);
      if (!seen || base - previousOrigin != width) {
        Bucket left = compare(base, width) >= 0 ? group(keys, base - width, width) : EMPTY;
        Adjacent pair = new Adjacent(left, here);
        if (pair.size() > floor) pairs.add(pair);
      }
      Bucket right = compare(base, -1L - width) <= 0 ? group(keys, base + width, width) : EMPTY;
      Adjacent pair = new Adjacent(here, right);
      if (pair.size() > floor) pairs.add(pair);
      previousOrigin = base;
      previousEnd = saturatingAdd(base, width - 1);
      seen = true;
    }
    return aggregate(keys, width, pairs, floor);
  }
}
