import research.algorithms.intervals.PhaseWindowCounter;
import java.nio.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;

public final class PhaseBench {
  static long after(long x, long w) {
    long residue = Long.remainderUnsigned(x, w);
    return residue == w - 1 ? 0 : residue + 1;
  }

  static int cmp(long a, long b) {
    return Long.compareUnsigned(a, b);
  }

  interface Counter {
    long run(long[] x, long w, int c);
  }

  record Method(String name, Counter f) {}

  record Move(long phase, long bin) {}

  record Case(String family, int n, long w, int c, int rep, Path path, String hash) {}

  // Sort +1 and -1 endpoints of all forbidden circular arcs, integrating uncovered lengths.
  static long events(long[] xs, long w, int c) {
    int pairs = xs.length - c;
    if (pairs <= 0) return w;
    long[] starts = new long[pairs], ends = new long[pairs];
    int m = 0, active = 0;
    for (int i = 0; i < pairs; ++i) {
      long x = xs[i], y = xs[i + c], gap = y - x;
      if (gap == 0) return 0;
      if (cmp(gap, w) >= 0) continue;
      long a = after(y, w), b = after(x, w);
      if (cmp(a, b) > 0) ++active;
      starts[m] = a ^ Long.MIN_VALUE;
      ends[m] = b ^ Long.MIN_VALUE;
      ++m;
    }
    Arrays.sort(starts, 0, m);
    Arrays.sort(ends, 0, m);
    long prev = 0, result = 0;
    int i = 0, j = 0;
    while (i < m || j < m) {
      long event = i == m ? ends[j] : j == m ? starts[i] : Math.min(starts[i], ends[j]);
      long p = event ^ Long.MIN_VALUE;
      if (active == 0) result += p - prev;
      while (i < m && starts[i] == event) {
        ++active;
        ++i;
      }
      while (j < m && ends[j] == event) {
        --active;
        ++j;
      }
      prev = p;
    }
    if (active == 0) result += w - prev;
    return result;
  }

  static long dense(long[] x, long w, int c) {
    if (x.length <= c) return w;
    int width = Math.toIntExact(w);
    int[] delta = new int[width];
    int active = 0;
    for (int i = 0; i < x.length - c; ++i) {
      long gap = x[i + c] - x[i];
      if (gap == 0) return 0;
      if (cmp(gap, w) >= 0) continue;
      int a = (int) after(x[i + c], w), b = (int) after(x[i], w);
      if (a > b) ++active;
      ++delta[a];
      --delta[b];
    }
    long result = 0;
    for (int d : delta) {
      active += d;
      if (active == 0) ++result;
    }
    return result;
  }

  static long bitset(long[] xs, long w, int c) {
    if (xs.length <= c) return w;
    int width = Math.toIntExact(w);
    BitSet allowed = new BitSet(width);
    allowed.set(0, width);
    for (int i = 0; i < xs.length - c; ++i) {
      long gap = xs[i + c] - xs[i];
      if (gap == 0) return 0;
      if (cmp(gap, w) >= 0) continue;
      int first = (int) after(xs[i], w), last = (int) Long.remainderUnsigned(xs[i + c], w);
      if (first <= last) {
        allowed.clear(0, first);
        allowed.clear(last + 1, width);
      } else allowed.clear(last + 1, first);
      if (allowed.isEmpty()) return 0;
    }
    return allowed.cardinality();
  }

  static long brute(long[] x, long w, int c) {
    long result = 0;
    for (long phase = 0; phase < w; ++phase) {
      int run = 0;
      long previous = 0;
      boolean before = false, ok = true;
      for (long v : x) {
        boolean under = cmp(v, phase) < 0;
        long bin = under ? 0 : Long.divideUnsigned(v - phase, w);
        run = run > 0 && under == before && bin == previous ? run + 1 : 1;
        if (run > c) {
          ok = false;
          break;
        }
        before = under;
        previous = bin;
      }
      if (ok) ++result;
    }
    return result;
  }

  // Direct occupancy oracle. At phase (x mod w)+1 a key moves from bin k to k-1.
  // For w=1 there are no moves. Otherwise valid bin k is less than 2^63;
  // wrapped -1 is therefore a unique representation of the bin left of zero.
  static long occupancy(long[] xs, long w, int c) {
    if (xs.length <= c) return w;
    HashMap<Long, Integer> bins = new HashMap<>();
    Move[] moves = new Move[xs.length];
    int m = 0, overloaded = 0;
    for (long x : xs) {
      long bin = Long.divideUnsigned(x, w);
      int current = bins.getOrDefault(bin, 0);
      if (current == c) ++overloaded;
      bins.put(bin, current + 1);
      long p = after(x, w);
      if (p != 0) moves[m++] = new Move(p, bin);
    }
    Arrays.sort(moves, 0, m, (a, b) -> cmp(a.phase, b.phase));
    long result = 0, last = 0;
    int i = 0;
    while (i < m) {
      long p = moves[i].phase;
      if (overloaded == 0) result += p - last;
      do {
        long src = moves[i].bin, dst = src - 1;
        int old = bins.get(src);
        if (old - 1 == c) --overloaded;
        if (old == 1) bins.remove(src);
        else bins.put(src, old - 1);
        int previous = bins.getOrDefault(dst, 0);
        if (previous == c) ++overloaded;
        bins.put(dst, previous + 1);
        ++i;
      } while (i < m && moves[i].phase == p);
      last = p;
    }
    if (overloaded == 0) result += w - last;
    return result;
  }

  static final List<Method> METHODS =
      List.of(
          new Method("phase-window-counter", PhaseWindowCounter::count),
          new Method("sparse-event-sweep", PhaseBench::events),
          new Method("key-occupancy-sweep", PhaseBench::occupancy),
          new Method("dense-difference", PhaseBench::dense),
          new Method("bitset", PhaseBench::bitset),
          new Method("direct-enumeration", PhaseBench::brute));

  static boolean eligible(String name, int n, long w) {
    if (name.equals("dense-difference") || name.equals("bitset")) return cmp(w, 1 << 20) <= 0;
    if (name.equals("direct-enumeration")) return cmp(w, 4096) <= 0 && n * w <= 2_000_000;
    return true;
  }

  static void check(long[] sorted, long w, int c) {
    long want = occupancy(sorted, w, c);
    for (Method m : METHODS)
      if (eligible(m.name, sorted.length, w) && m.f.run(sorted, w, c) != want)
        throw new AssertionError(
            m.name + " " + Long.toUnsignedString(w) + " " + c + " " + Arrays.toString(sorted));
  }

  static void selfTest() {
    for (int n = 0; n <= 8; ++n)
      for (int bits = 0; bits < (1 << n); ++bits) {
        long[] xs = new long[n];
        for (int i = 0; i < n; ++i) xs[i] = (i == 0 ? 0 : xs[i - 1]) + ((bits >>> i) & 1);
        for (int c = 1; c <= 3; ++c) for (int w = 1; w <= 10; ++w) check(xs, w, c);
      }
    Random random = new Random(454713);
    for (int i = 0; i < 600; ++i) {
      long[] xs = new long[1 + random.nextInt(32)];
      for (int j = 0; j < xs.length; ++j) xs[j] = random.nextLong() ^ Long.MIN_VALUE;
      Arrays.sort(xs);
      for (int j = 0; j < xs.length; ++j) xs[j] ^= Long.MIN_VALUE;
      long[] widths = {1, 2, 47, Long.MIN_VALUE, -2L, -1L};
      check(xs, widths[i % widths.length], 1 + random.nextInt(4));
    }
    for (long w : new long[] {1, 2, 7, Long.MAX_VALUE, Long.MIN_VALUE, -2L, -1L})
      for (int c = 1; c <= 4; ++c)
        check(new long[] {0, 0, 1, Long.MAX_VALUE, Long.MIN_VALUE, -2L, -1L, -1L}, w, c);
    PhaseWindowCounter.main(new String[0]);
  }

  public static void main(String[] args) throws Exception {
    selfTest();
    if (args.length == 1 && args[0].equals("--check")) {
      System.out.println("Java phase checks passed");
      return;
    }
    Path mf = Path.of(args[0]).toAbsolutePath();
    List<String> lines = Files.readAllLines(mf);
    var cases = new ArrayList<Case>();
    for (String line : lines.subList(1, lines.size())) {
      String[] p = line.split(",");
      cases.add(
          new Case(
              p[0],
              Integer.parseInt(p[1]),
              Long.parseUnsignedLong(p[2]),
              Integer.parseInt(p[3]),
              Integer.parseInt(p[4]),
              mf.getParent().resolve(p[5]),
              p[6]));
    }
    Collections.shuffle(cases, new Random(59163));
    cases.sort(Comparator.comparingInt(Case::rep));
    var order = new Random(627853);
    System.out.println("language,family,n,w,c,rep,method,elapsed_ns,route,result");
    for (Case c : cases) {
      byte[] bytes = Files.readAllBytes(c.path);
      if (bytes.length != 8L * c.n
          || !HexFormat.of()
              .formatHex(MessageDigest.getInstance("SHA-256").digest(bytes))
              .equals(c.hash)) throw new AssertionError("fixture hash");
      long[] a = new long[c.n];
      ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN).asLongBuffer().get(a);
      for (int i = 1; i < a.length; ++i)
        if (cmp(a[i - 1], a[i]) > 0) throw new AssertionError("unsorted fixture");
      long want = occupancy(a, c.w, c.c);
      // All measured implementations, including occupancy, are cross-checked against an independent
      // sweep.
      if (events(a, c.w, c.c) != want) throw new AssertionError("oracle disagreement");
      var methods = new ArrayList<>(METHODS);
      Collections.shuffle(methods, order);
      for (Method m : methods)
        if (eligible(m.name, c.n, c.w)) {
          long begin = System.nanoTime(), result = m.f.run(a, c.w, c.c);
          long elapsed = System.nanoTime() - begin;
          if (result != want) throw new AssertionError(c + " " + m.name);
          if (c.rep > 0)
            System.out.println(
                "java,"
                    + c.family
                    + ","
                    + c.n
                    + ","
                    + Long.toUnsignedString(c.w)
                    + ","
                    + c.c
                    + ","
                    + c.rep
                    + ","
                    + m.name
                    + ","
                    + elapsed
                    + ",na,"
                    + Long.toUnsignedString(result));
        }
    }
  }
}
