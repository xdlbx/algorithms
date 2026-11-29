import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.*;
import research.algorithms.intervals.AnchorMaskCounter;

public final class AnchorDiagnostic {
    record Entry(String name, PhaseBench.Counter function) {}
    record Input(String month, long[] keys, long expected) {}

    static long prefix(long n) { return n == 64 ? -1L : (1L << n) - 1; }

    // Narrow public route only. The shipped implementation handles larger widths.
    static long narrow(long[] xs, long w, int c, boolean one, boolean literal) {
        if (w <= 0 || w > 64 || c < 1 || (literal && w != 61))
            throw new IllegalArgumentException();
        long bits = prefix(w);
        for (int i = 0; i < xs.length - c; i++) {
            long x = xs[i], y = xs[i+c], gap = y - x;
            if (Long.compareUnsigned(gap, w) >= 0) continue;
            if (gap == 0) return 0;
            long u = literal ? Long.remainderUnsigned(x, 61) : Long.remainderUnsigned(x, w);
            long a = u == w-1 ? 0 : u+1;
            long end = u+gap;
            long b = one ? (end >= w ? end-w : end)
                         : (literal ? Long.remainderUnsigned(y, 61) : Long.remainderUnsigned(y, w));
            // The retained arc includes both a and b and may cross phase zero.
            long below = prefix(a), through = prefix(b+1);
            bits &= a <= b ? through & ~below : through | ~below;
            if (bits == 0) return 0;
        }
        return Long.bitCount(bits);
    }

    static Input read(Path f, String digest, long answer) throws Exception {
        byte[] raw = Files.readAllBytes(f);
        if (raw.length != 2048 || !HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(raw)).equals(digest))
            throw new IllegalArgumentException("fixture " + f);
        long[] xs = new long[256];
        ByteBuffer.wrap(raw).order(ByteOrder.LITTLE_ENDIAN).asLongBuffer().get(xs);
        return new Input(f.getFileName().toString(), xs, answer);
    }

    public static void main(String[] argv) throws Exception {
        Path data = Path.of(argv[0]);
        Random order = new Random(Long.parseLong(argv[1]));
        // A parsed dynamic width leaves both dynamic and literal controls observable.
        long width = Long.parseLong(argv[2]);
        var inputs = List.of(read(data.resolve("2009-01.u64le"), "ae564092c75d55afba369ad0a88fef041844253a4c28a0909610d8419d67da99", 5),
                             read(data.resolve("2009-02.u64le"), "cdade9c06651d139bdaa94f41c6f653c7389f4f253dd2c418ca60cf6ccadc8d4", 0));
        var methods = new TreeMap<String, PhaseBench.Counter>(AnchorBench.METHODS);
        methods.put("early-proof", EarlyProof::count);
        methods.put("separated", EarlyProof::separated);
        methods.put("crowded", EarlyProof::crowded);
        methods.put("one", (xs,w,c) -> narrow(xs,w,c,true,false));
        methods.put("two", (xs,w,c) -> narrow(xs,w,c,false,false));
        methods.put("one-61", (xs,w,c) -> narrow(xs,61,c,true,true));
        methods.put("two-61", (xs,w,c) -> narrow(xs,61,c,false,true));
        methods.put("anchor-61", (xs,w,c) -> AnchorMaskCounter.count(xs,61,c));
        methods.put("dense-61", (xs,w,c) -> PhaseBench.dense(xs,61,c));
        methods.put("bitset-61", (xs,w,c) -> PhaseBench.bitset(xs,61,c));
        var schedule = new ArrayList<Map.Entry<Input,Entry>>();
        for (Input input : inputs) for (var e : methods.entrySet())
            schedule.add(Map.entry(input, new Entry(e.getKey(),e.getValue())));
        System.out.println("round,month,method,elapsed_ns,calls");
        for (int round=-2; round<7; round++) {
            Collections.shuffle(schedule,order);
            for (var item : schedule) {
                Input input = item.getKey();
                Entry method = item.getValue();
                long start = System.nanoTime(), elapsed;
                int calls = 0;
                do {
                    for (int j=0;j<8;j++) {
                        long value = method.function.run(input.keys, width, 1);
                        if (value != input.expected) throw new AssertionError(method.name);
                    }
                    calls += 8;
                    elapsed = System.nanoTime() - start;
                } while (elapsed < 5_000_000);
                if (round>=0) System.out.println(round+","+input.month+","+method.name+","+elapsed+","+calls);
            }
        }
    }
}
