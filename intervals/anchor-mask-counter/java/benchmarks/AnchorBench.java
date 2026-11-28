import java.io.PrintWriter;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.Map;
import research.algorithms.intervals.AnchorMaskCounter;
import research.algorithms.intervals.PhaseWindowCounter;

public final class AnchorBench {
    static long scalar(long[] keys, long w, int c) {
        return Projected.dispatch(keys, w, c, AnchorBench::scalarAnchored);
    }

    static long scalarAnchored(long[] keys, long w, int c, long anchor, int length) {
        int limit = keys.length - c;
        long valid = 0, phase = anchor;
        for (long j = 0; j < length; ++j) {
            int i = 0;
            for (; i < limit; ++i) {
                long x = keys[i], gap = keys[i+c] - x;
                if (Long.compareUnsigned(gap, w) >= 0) continue;
                long r = Long.remainderUnsigned(x, w);
                long d = Long.compareUnsigned(phase, r) > 0 ? phase-r : w-(r-phase);
                if (Long.compareUnsigned(d, gap) > 0) break;
            }
            if (i == limit) ++valid;
            phase = phase == w-1 ? 0 : phase+1;
        }
        return valid;
    }

    static final Map<String, PhaseBench.Counter> METHODS = Map.of(
        "anchor-mask", AnchorMaskCounter::count, "phase-window", PhaseWindowCounter::count,
        "anchor-scalar", AnchorBench::scalar, "anchor-difference", Projected::count,
        "endpoint-sweep", PhaseBench::events, "dense-difference", PhaseBench::dense,
        "bitset", PhaseBench::bitset, "direct", PhaseBench::brute);

    public static void main(String[] args) throws Exception {
        Path directory = Path.of(args[0]);
        var batches = new HashMap<String, Integer>();
        var digest = MessageDigest.getInstance("SHA-256");
        try (var lines = Files.lines(directory.resolve("schedule.csv"));
             var out = new PrintWriter(Files.newBufferedWriter(Path.of(args[1])))) {
            out.println("language,family,n,w,c,rep,method,order,elapsed_ns,calls,result");
            for (String line : (Iterable<String>)lines.skip(1)::iterator) {
                String[] f = line.split(",");
                int n = Integer.parseInt(f[1]), c = Integer.parseInt(f[3]), rep = Integer.parseInt(f[4]);
                long w = Long.parseUnsignedLong(f[2]), expected = Long.parseUnsignedLong(f[7]);
                byte[] raw = Files.readAllBytes(directory.resolve(f[5]));
                if (raw.length != 8*n || !HexFormat.of().formatHex(digest.digest(raw)).equals(f[6])) {
                    throw new AssertionError(f[5]);
                }
                long[] keys = new long[n];
                ByteBuffer.wrap(raw).order(ByteOrder.LITTLE_ENDIAN).asLongBuffer().get(keys);
                String[] methods = f[8].split("\\|");
                for (int order = 0; order < methods.length; ++order) {
                    String method = methods[order], key = f[0]+"/"+n+"/"+method;
                    var fn = METHODS.get(method);
                    int chunk = rep == 0 ? 1 : batches.get(key);
                    int calls = 0;
                    long result = 0, elapsed = 0;
                    while (true) {
                        long start = System.nanoTime();
                        for (int k=0; k<chunk; ++k) {
                            result = fn.run(keys, w, c);
                            if (result != expected) throw new AssertionError(key+" "+result+" expected "+expected);
                        }
                        elapsed += Math.max(1L, System.nanoTime()-start);
                        calls += chunk;
                        if (rep == 0 || elapsed >= 250000 || calls == 4096) break;
                        chunk = (int)Math.min(4096-calls, ((500000-elapsed)*calls+elapsed-1)/elapsed);
                    }
                    if (rep==0) batches.put(key, (int)Math.min(4096, (500000+elapsed-1)/elapsed));
                    out.printf("Java,%s,%d,%d,%d,%d,%s,%d,%d,%d,%d%n", f[0],n,w,c,rep,method,order,elapsed,calls,result);
                }
                out.flush();
            }
        }
    }
}
