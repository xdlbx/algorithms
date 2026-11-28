import research.algorithms.sorting.AnySpacingPairSort;
import research.algorithms.sorting.ExactSlotSort;
import research.algorithms.sorting.MeanWidthPairSort;
import research.algorithms.sorting.OneSpillSort;
import research.algorithms.sorting.TwinBucketSort;
import it.unimi.dsi.fastutil.longs.LongArrays;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.*;

public final class Benchmark {
  interface Sort {
    String run(long[] a);
  }

  record Method(String name, Sort sort) {}

  record Case(String family, int n, int rep, Path file, String sha) {}

  static void flip(long[] a) {
    for (int i = 0; i < a.length; ++i) a[i] ^= Long.MIN_VALUE;
  }

  static String jdk(long[] a) {
    flip(a);
    Arrays.sort(a);
    flip(a);
    return "na";
  }

  static String jdkRotate(long[] a) {
    Arrays.sort(a);
    if (a.length < 2 || a[0] >= 0 || a[a.length - 1] < 0) return "na";
    int lo = 0, hi = a.length;
    while (lo < hi) {
      int mid = lo + ((hi - lo) >>> 1);
      if (a[mid] < 0) lo = mid + 1;
      else hi = mid;
    }
    // Signed sorting gives negatives then nonnegatives. Unsigned order rotates the two runs.
    int split = lo, right = a.length - split;
    if (split <= right) {
      long[] saved = Arrays.copyOf(a, split);
      System.arraycopy(a, split, a, 0, right);
      System.arraycopy(saved, 0, a, right, split);
    } else {
      long[] saved = Arrays.copyOfRange(a, split, a.length);
      System.arraycopy(a, 0, a, right, split);
      System.arraycopy(saved, 0, a, 0, right);
    }
    return "na";
  }

  static String parallel(long[] a) {
    flip(a);
    Arrays.parallelSort(a);
    flip(a);
    return "na";
  }

  static String fastutil(long[] a) {
    flip(a);
    LongArrays.radixSort(a);
    flip(a);
    return "na";
  }

  static String radix(long[] a) {
    if (a.length < 2) return "na";
    long diff = 0;
    for (long x : a) diff |= x ^ a[0];
    if (diff == 0) return "na";
    long[] input = a, output = new long[a.length];
    int[] count = new int[256];
    for (int shift = 0; shift < 64; shift += 8) {
      if (((diff >>> shift) & 255) == 0) continue;
      Arrays.fill(count, 0);
      for (long x : input) ++count[(int) (x >>> shift) & 255];
      int sum = 0;
      for (int j = 0; j < 256; ++j) {
        int f = count[j];
        count[j] = sum;
        sum += f;
      }
      for (long x : input) output[count[(int) (x >>> shift) & 255]++] = x;
      long[] tmp = output;
      output = input;
      input = tmp;
    }
    if (input != a) System.arraycopy(input, 0, a, 0, a.length);
    return "na";
  }

  static String compressedCounting(long[] a) {
    if (a.length < 2) return "na";
    long lo = a[0], hi = lo, differences = 0;
    for (long x : a) {
      differences |= a[0] ^ x;
      if (Long.compareUnsigned(x, lo) < 0) lo = x;
      if (Long.compareUnsigned(x, hi) > 0) hi = x;
    }
    if (differences == 0) return "na";
    int shift = Long.numberOfTrailingZeros(differences);
    long span = (hi - lo) >>> shift;
    if (Long.compareUnsigned(span, Math.min(4L * a.length, Integer.MAX_VALUE - 8L)) >= 0)
      return jdk(a);
    int[] counts = new int[(int) span + 1];
    for (long x : a) ++counts[(int) ((x - lo) >>> shift)];
    int out = 0;
    for (int i = 0; i < counts.length; ++i) {
      Arrays.fill(a, out, out + counts[i], lo + ((long) i << shift));
      out += counts[i];
    }
    return "na";
  }

  static String matchedBucket(long[] a) {
    if (a.length < 2) return "na";
    long lo = a[0], hi = lo;
    for (long x : a) {
      if (Long.compareUnsigned(x, lo) < 0) lo = x;
      if (Long.compareUnsigned(x, hi) > 0) hi = x;
    }
    int shift = 64 - Long.numberOfLeadingZeros(Long.divideUnsigned(hi - lo, a.length));
    long base = lo >>> shift, last = (hi >>> shift) - base;
    if (last >= Integer.MAX_VALUE - 8) return jdk(a);
    int[] ends = new int[(int) last + 1];
    for (long x : a) ++ends[(int) ((x >>> shift) - base)];
    int sum = 0;
    for (int j = 0; j < ends.length; ++j) {
      int f = ends[j];
      ends[j] = sum;
      sum += f;
    }
    long[] tmp = new long[a.length];
    for (long x : a) tmp[ends[(int) ((x >>> shift) - base)]++] = x;
    int prev = 0;
    for (int end : ends) {
      // shift <= 63, so all members of an absolute bin have the same sign bit.
      if (end - prev > 1) Arrays.sort(tmp, prev, end);
      prev = end;
    }
    System.arraycopy(tmp, 0, a, 0, a.length);
    return "na";
  }

  static final List<Method> METHODS =
      List.of(
          new Method("dyadic-strict", ExactSlotSort::sort),
          new Method("dyadic-one-spill", OneSpillSort::sort),
          new Method("dyadic-pair-buckets", TwinBucketSort::sort),
          new Method("spacing-pair-sort", AnySpacingPairSort::sort),
          new Method("mean-width-pair-sort", MeanWidthPairSort::sort),
          new Method("jdk-arrays-sort", Benchmark::jdk),
          new Method("jdk-sort-rotate", Benchmark::jdkRotate),
          new Method("jdk-arrays-parallel-sort", Benchmark::parallel),
          new Method("fastutil-radix", Benchmark::fastutil),
          new Method("byte-lsd-radix", Benchmark::radix),
          new Method("compressed-counting", Benchmark::compressedCounting),
          new Method("matched-bucket", Benchmark::matchedBucket));

  static long[] checkedReference(long[] input) {
    Long[] boxed = Arrays.stream(input).boxed().toArray(Long[]::new);
    Arrays.sort(boxed, Long::compareUnsigned);
    return Arrays.stream(boxed).mapToLong(Long::longValue).toArray();
  }

  static void verify(long[] input) {
    long[] expected = checkedReference(input);
    for (Method m : METHODS) {
      long[] copy = input.clone();
      m.sort.run(copy);
      if (!Arrays.equals(copy, expected)) throw new AssertionError(m.name);
    }
  }

  static void route(Method m, long[] input, String expectedRoute) {
    long[] actual = input.clone();
    String actualRoute = m.sort.run(actual);
    if (!expectedRoute.equals(actualRoute) || !Arrays.equals(checkedReference(input), actual))
      throw new AssertionError(m.name + " " + actualRoute + " expected " + expectedRoute);
  }

  static void selfTest() {
    for (long[] a :
        new long[][] {
          {},
          {-1},
          {0, -1},
          {-1, 0, Long.MIN_VALUE, Long.MAX_VALUE},
          {0, 0, 0},
          {-1, -1, 0, Long.MIN_VALUE},
          {10, 17, 14, 2, 1, 9},
          {9, 9, 24, 0}
        }) verify(a);
    Random rnd = new Random(73923029L);
    for (int i = 0; i < 300; ++i) {
      int n = rnd.nextInt(129);
      long[] a = new long[n];
      for (int j = 0; j < n; ++j)
        a[j] =
            switch (i % 4) {
              case 0 -> rnd.nextLong();
              case 1 -> -1L - rnd.nextInt(40);
              case 2 -> rnd.nextInt(9) + Long.MAX_VALUE - 4;
              default -> (j * 73L) + rnd.nextInt(73);
            };
      verify(a);
    }
    route(METHODS.get(0), new long[] {8, 0, 24, 16}, "placed");
    route(METHODS.get(0), new long[] {8, 0, 24, 9}, "collision_fallback");
    route(METHODS.get(1), new long[] {8, 0, 24, 9}, "repaired");
    route(METHODS.get(1), new long[] {8, 0, 24, 8}, "repaired");
    route(METHODS.get(1), new long[] {8, 0, 8, 8, 32}, "collision_fallback");
    route(METHODS.get(2), new long[] {16, 0, 16, 0}, "pairs");
    route(METHODS.get(2), new long[] {8, 0, 8, 8, 32}, "collision_fallback");
    route(METHODS.get(3), new long[] {8, 0, 8, 8, 32}, "collision_fallback");
    route(METHODS.get(4), new long[] {8, 0, 8, 8, 32}, "collision_fallback");
    for (Method m : METHODS.subList(0, 5)) route(m, new long[0], "trivial");
  }

  public static void main(String[] args) throws Exception {
    selfTest();
    if (args.length == 1 && args[0].equals("--check")) {
      System.out.println("Java self-tests passed");
      return;
    }
    if (args.length != 1) throw new IllegalArgumentException("pass manifest.csv");
    Path manifest = Path.of(args[0]).toAbsolutePath();
    var cases = new ArrayList<Case>();
    var lines = Files.readAllLines(manifest);
    for (String line : lines.subList(1, lines.size())) {
      String[] p = line.split(",");
      cases.add(
          new Case(
              p[0],
              Integer.parseInt(p[1]),
              Integer.parseInt(p[2]),
              manifest.getParent().resolve(p[3]),
              p[4]));
    }
    Collections.shuffle(cases, new Random(59163));
    cases.sort(Comparator.comparingInt(Case::rep)); // all rep=0 warmups first
    Random order = new Random(627853);
    System.out.println("language,family,n,rep,method,elapsed_ns,route");
    for (Case c : cases) {
      byte[] bytes = Files.readAllBytes(c.file);
      if (bytes.length != 8L * c.n
          || !HexFormat.of()
              .formatHex(MessageDigest.getInstance("SHA-256").digest(bytes))
              .equals(c.sha)) throw new AssertionError("fixture damage: " + c.file);
      long[] input = new long[c.n];
      ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN).asLongBuffer().get(input);
      long[] expected = input.clone();
      jdk(expected);
      var methods = new ArrayList<>(METHODS);
      Collections.shuffle(methods, order);
      for (Method m : methods) {
        long[] actual = input.clone();
        long start = System.nanoTime();
        String route = m.sort.run(actual);
        long elapsed = System.nanoTime() - start;
        if (!Arrays.equals(actual, expected)) throw new AssertionError(c + " " + m.name);
        if (c.rep > 0)
          System.out.println(
              "java," + c.family + "," + c.n + "," + c.rep + "," + m.name + "," + elapsed + ","
                  + route);
      }
    }
  }
}
