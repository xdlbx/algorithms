package research.algorithms.intervals;

import java.util.ArrayList;
import java.util.Arrays;

/**
 * Full peak occupancy histogram across integer grid origins for sorted unsigned 64-bit timestamps.
 */
public final class RankRasterProfile {
  private RankRasterProfile() {}

  private static long[] sparse(long[] counts) {
    int n = 0;
    for (long v : counts) if (v != 0) n++;
    long[] profile = new long[2 * n];
    int next = 0;
    for (int h = 0; h < counts.length; h++)
      if (counts[h] != 0) {
        profile[next++] = h;
        profile[next++] = counts[h];
      }
    return profile;
  }

  private static long[] compact(long[] x, long w) {
    long[] hist = new long[x.length + 1];
    hist[x.length] = w - (x[x.length - 1] - x[0]);
    for (int j = 1; j < x.length; j++) hist[Math.max(j, x.length - j)] += x[j] - x[j - 1];
    return sparse(hist);
  }

  private record Event(long phase, int bin) {}

  // On a sparse domain each timestamp crosses one aligned boundary at residue+1.
  private static long[] sweep(long[] x, long w) {
    var events = new ArrayList<Event>(x.length);
    var levels = new ArrayList<Integer>();
    levels.add(0);
    long previous = 0;
    boolean seen = false;
    for (long value : x) {
      long residue = Long.remainderUnsigned(value, w), base = value - residue;
      if (!seen || base != previous) {
        if (seen && base - previous != w) levels.add(0);
        levels.add(0);
        previous = base;
        seen = true;
      }
      int id = levels.size() - 1;
      levels.set(id, levels.get(id) + 1);
      if (residue != w - 1) events.add(new Event(residue + 1, id));
    }
    int[] loads = new int[levels.size()], freq = new int[x.length + 1];
    int top = 0;
    for (int k = 0; k < loads.length; k++) {
      int h = levels.get(k);
      loads[k] = h;
      freq[h]++;
      top = Math.max(top, h);
    }
    events.sort((a, b) -> Long.compareUnsigned(a.phase, b.phase));
    long[] hist = new long[x.length + 1];
    long prev = 0;
    for (int i = 0; i < events.size(); ) {
      long p = events.get(i).phase;
      hist[top] += p - prev;
      do {
        int id = events.get(i++).bin;
        freq[loads[id]]--;
        freq[--loads[id]]++;
        freq[loads[id - 1]]--;
        freq[++loads[id - 1]]++;
        top = Math.max(top, loads[id - 1]);
      } while (i < events.size() && events.get(i).phase == p);
      while (freq[top] == 0) --top;
      prev = p;
    }
    hist[top] += w - prev;
    return sparse(hist);
  }

  private static long[] dense(long[] x, int w, int span) {
    int rows = (span + w) / w + 1;
    int[] prefix = new int[(rows + 1) * w];
    long origin = x[0];
    // Last-rank writes count duplicates; a prefix maximum fills missing clock ticks.
    for (int i = 0; i < x.length; i++) prefix[w + 1 + (int) (x[i] - origin)] = i + 1;
    int last = 0;
    for (int i = w + 1; i <= w + span + 1; i++) {
      last = Math.max(last, prefix[i]);
      prefix[i] = last;
    }
    Arrays.fill(prefix, w + span + 1, prefix.length, x.length);
    int[] peaks = new int[w];
    for (int k = 0; k < rows; k++) {
      int lo = k * w, hi = lo + w;
      for (int p = 0; p < w; p++) peaks[p] = Math.max(peaks[p], prefix[hi + p] - prefix[lo + p]);
    }
    int max = 0;
    for (int v : peaks) max = Math.max(max, v);
    long[] hist = new long[max + 1];
    for (int v : peaks) hist[v]++;
    return sparse(hist);
  }

  /** The return stores alternating peak and unsigned phase-count words in increasing peak order. */
  public static long[] profile(long[] sorted, long width) {
    if (width == 0) throw new IllegalArgumentException("positive width required");
    if (sorted.length == 0) return new long[] {0, width};
    long span = sorted[sorted.length - 1] - sorted[0];
    if (span == 0) return new long[] {sorted.length, width};
    if (Long.compareUnsigned(span, width) < 0) return compact(sorted, width);
    if (Long.compareUnsigned(span, 4194304) >= 0
        || Long.compareUnsigned(width, 1048576) > 0
        || span + 3 * width + 1 > 8388608
        || span > 65535 && sorted.length < (span + 16) / 16) return sweep(sorted, width);
    return dense(sorted, (int) width, (int) span);
  }
}
