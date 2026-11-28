import java.io.*;
import research.algorithms.intervals.AnchorMaskCounter;
import research.algorithms.intervals.PhaseWindowCounter;

public final class CorpusReader {
    public static void main(String[] argv) throws IOException {
        try (DataInputStream src = new DataInputStream(new BufferedInputStream(new FileInputStream(argv[0])));
             DataOutputStream out = new DataOutputStream(new BufferedOutputStream(System.out))) {
            int cases = src.readInt();
            for (int k = 0; k < cases; ++k) {
                long w = src.readLong();
                int cap = src.readInt();
                long[] keys = new long[src.readInt()];
                for (int i = 0; i < keys.length; ++i) keys[i] = src.readLong();
                out.writeLong(PhaseWindowCounter.count(keys, w, cap));
                out.writeLong(AnchorMaskCounter.count(keys, w, cap));
            }
            if (src.read() != -1) throw new IOException("extra fixture bytes");
        }
    }
}
