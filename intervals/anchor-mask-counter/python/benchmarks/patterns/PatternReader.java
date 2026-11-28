import java.io.*;
import research.algorithms.intervals.AnchorMaskCounter;
public final class PatternReader {
    public static void main(String[] args) throws IOException {
        try (DataInputStream in = new DataInputStream(new BufferedInputStream(new FileInputStream(args[0])));
             OutputStream out = new BufferedOutputStream(System.out)) {
            for (;;) {
                long width;
                try { width = in.readLong(); } catch (EOFException end) { break; }
                int n = in.readInt();
                long[] keys = new long[n];
                for (int i = 0; i < n; ++i) keys[i] = in.readLong();
                long answer = AnchorMaskCounter.count(keys, width, 1);
                if (Long.compareUnsigned(answer, 64) > 0) throw new AssertionError(answer);
                out.write((int)answer);
            }
        }
    }
}
