/** Checked direct-address alternatives for the same in-place unsigned-long sorting API. */
public final class Strong {
    private Strong() {}

    private static final class Bounds {
        final long low;
        final long span;

        Bounds(long[] values) {
            long min = values[0];
            long max = min;
            for (long value : values) {
                if (Long.compareUnsigned(value, min) < 0) min = value;
                if (Long.compareUnsigned(value, max) > 0) max = value;
            }
            low = min;
            // Unsigned subtraction represents the entire [0, 2^64 - 1] span.
            span = max - min;
        }
    }

    private static boolean mark(long[] bits, long index) {
        int word = (int) (index >>> 6);
        long mask = 1L << (index & 63);
        long previous = bits[word];
        bits[word] = previous | mask;
        return (previous & mask) == 0;
    }

    private static void emit(long[] values, long[] bits, long low, long step) {
        int out = 0;
        for (int i = 0; i < bits.length; i++) {
            long word = bits[i];
            while (word != 0) {
                long rank = ((long) i << 6) + Long.numberOfTrailingZeros(word);
                values[out++] = low + step * rank;
                word &= word - 1;
            }
        }
    }

    // Newton lifting doubles the number of correct low bits at each iteration.
    // An odd number is its own inverse modulo 8, giving 96 bits after five lifts.
    private static long oddInverse(long odd) {
        long inverse = odd;
        for (int i = 0; i < 5; i++) inverse *= 2 - odd * inverse;
        return inverse;
    }

    public static String bitmap(long[] values) {
        if (values.length < 2) return "trivial";
        Bounds b = new Bounds(values);
        if (b.span == 0) return "all_equal";
        if (Long.compareUnsigned(b.span, 64L * values.length) >= 0) {
            return Benchmark.jdkRotate(values);
        }
        long[] seen = new long[(int) (b.span >>> 6) + 1];
        for (long value : values) {
            if (!mark(seen, value - b.low)) return Benchmark.jdkRotate(values);
        }
        emit(values, seen, b.low, 1);
        return "unique_bitmap";
    }

    public static String counting(long[] values) {
        if (values.length < 2) return "trivial";
        Bounds b = new Bounds(values);
        if (b.span == 0) return "all_equal";
        long cap = Math.min(16L * values.length, Integer.MAX_VALUE - 8L);
        if (Long.compareUnsigned(b.span, cap) >= 0) return Benchmark.jdkRotate(values);
        int[] counts = new int[(int) b.span + 1];
        for (long value : values) counts[(int) (value - b.low)]++;
        int out = 0;
        for (int rank = 0; rank < counts.length; rank++) {
            for (int copies = counts[rank]; copies > 0; copies--) values[out++] = b.low + rank;
        }
        return "direct_counting";
    }

    public static String progression(long[] values) {
        int n = values.length;
        if (n < 2) return "trivial";
        Bounds b = new Bounds(values);
        if (b.span == 0) return "all_equal";
        long step = Long.divideUnsigned(b.span, n - 1L);
        if (step == 0 || step * (n - 1L) != b.span) return Benchmark.jdkRotate(values);

        int shift = Long.numberOfTrailingZeros(step);
        long inverse = oddInverse(step >>> shift);
        long lowMask = (1L << shift) - 1;
        long[] seen = new long[((n - 1) >>> 6) + 1];
        for (long value : values) {
            long delta = value - b.low;
            long rank = (delta >>> shift) * inverse;
            // For rank < n the proposed step * rank cannot exceed span, so
            // divisibility by 2^shift and equality modulo 2^64 suffice.
            if ((delta & lowMask) != 0 || Long.compareUnsigned(rank, n) >= 0 || !mark(seen, rank)) {
                return Benchmark.jdkRotate(values);
            }
        }
        long value = b.low;
        for (int i = 0; i < n; i++, value += step) values[i] = value;
        return "verified_progression";
    }

    private static long gcd(long a, long b) {
        while (b != 0) {
            long remainder = Long.remainderUnsigned(a, b);
            a = b;
            b = remainder;
        }
        return a;
    }

    public static String gcdBitmap(long[] values) {
        if (values.length < 2) return "trivial";
        Bounds b = new Bounds(values);
        if (b.span == 0) return "all_equal";
        long step = b.span;
        for (long value : values) {
            step = gcd(step, value - b.low);
            if (step == 1) break;
        }
        long last = Long.divideUnsigned(b.span, step);
        if (Long.compareUnsigned(last, 64L * values.length) >= 0) return Benchmark.jdkRotate(values);
        int shift = Long.numberOfTrailingZeros(step);
        long inverse = oddInverse(step >>> shift);
        long[] seen = new long[(int) (last >>> 6) + 1];
        for (long value : values) {
            // The GCD pass establishes exact divisibility, even when the high bit is set.
            long rank = ((value - b.low) >>> shift) * inverse;
            if (!mark(seen, rank)) return Benchmark.jdkRotate(values);
        }
        emit(values, seen, b.low, step);
        return "gcd_bitmap";
    }
}
