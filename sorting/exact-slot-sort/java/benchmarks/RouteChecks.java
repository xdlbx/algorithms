import java.math.BigInteger;
import java.util.*;

/** Independent finite histogram oracle, using mathematical nonnegative integers. */
public final class RouteChecks {
  static BigInteger unsigned(long x) {
    return x >= 0 ? BigInteger.valueOf(x) : BigInteger.valueOf(x & Long.MAX_VALUE).setBit(63);
  }

  static String expected(long[] input, int method) {
    int n = input.length;
    if (n < 2) return "trivial";
    List<BigInteger> keys = Arrays.stream(input).mapToObj(RouteChecks::unsigned).toList();
    BigInteger lo = Collections.min(keys), hi = Collections.max(keys);
    BigInteger quotient = hi.subtract(lo).divide(BigInteger.valueOf(n));
    BigInteger width =
        switch (method) {
          case 3 -> BigInteger.ONE.shiftLeft(quotient.add(BigInteger.ONE).bitLength() - 1);
          case 4 -> quotient.add(BigInteger.ONE);
          default -> BigInteger.ONE.shiftLeft(quotient.bitLength());
        };
    var counts = new TreeMap<BigInteger, Integer>();
    for (BigInteger x : keys) {
      BigInteger rank =
          method == 4 ? x.subtract(lo).divide(width) : x.divide(width).subtract(lo.divide(width));
      counts.merge(rank, 1, Integer::sum);
    }
    if (method < 2 && !counts.lastKey().equals(BigInteger.valueOf(n - 1))) return "range_fallback";
    int extras = n - counts.size(), max = Collections.max(counts.values());
    if (method == 0 && extras > 0 || method == 1 && extras > 1 || method >= 2 && max > 2)
      return "collision_fallback";
    return extras == 0 ? "placed" : method == 1 ? "repaired" : "pairs";
  }

  static void check(long[] a) {
    long[] want = Benchmark.checkedReference(a);
    for (int i = 0; i < 5; ++i) {
      long[] copy = a.clone();
      String actual = Benchmark.METHODS.get(i).sort().run(copy);
      String route = expected(a, i);
      if (!route.equals(actual) || !Arrays.equals(copy, want))
        throw new AssertionError(Benchmark.METHODS.get(i).name() + " " + Arrays.toString(a));
    }
  }

  public static void main(String[] args) {
    long[] alphabet = {0, 3, Long.MIN_VALUE, -1};
    int checked = 0;
    for (int n = 0; n <= 6; ++n) {
      for (int bits = 0; bits < (1 << (2 * n)); ++bits) {
        long[] a = new long[n];
        for (int i = 0; i < n; ++i) a[i] = alphabet[(bits >>> (2 * i)) & 3];
        check(a);
        ++checked;
      }
    }
    Random random = new Random(983441L);
    for (int i = 0; i < 400; ++i) {
      long[] a = new long[2 + random.nextInt(128)];
      long base = random.nextLong(), width = 1 + random.nextInt(16_384);
      for (int j = 0; j < a.length; ++j)
        a[j] = i % 2 == 0 ? random.nextLong() : base + j * width + random.nextInt((int) width);
      check(a);
      ++checked;
    }
    System.out.println("Java sorted output and exact routes passed " + checked + " input vectors.");
  }
}
