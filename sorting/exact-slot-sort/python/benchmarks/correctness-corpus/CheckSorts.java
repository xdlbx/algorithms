import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import research.algorithms.sorting.*;

public final class CheckSorts {
    interface Sort { String apply(long[] keys); }
    static final Sort[] METHODS = {ExactSlotSort::sort, OneSpillSort::sort, TwinBucketSort::sort,
                                   AnySpacingPairSort::sort, MeanWidthPairSort::sort};
    static final String[] LABELS = {"trivial","placed","range_fallback","collision_fallback","repaired","pairs"};

    static long[] vector(DataInputStream stream,int n) throws Exception {
        byte[] bytes=stream.readNBytes(Math.multiplyExact(8,n));
        if (bytes.length!=8*n) throw new IllegalArgumentException("truncated vector");
        long[] result=new long[n];
        ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN).asLongBuffer().get(result);
        return result;
    }

    public static void main(String[] args) throws Exception {
        try (var in=new DataInputStream(new BufferedInputStream(Files.newInputStream(Path.of(args[0]))))) {
            if (!new String(in.readNBytes(8),StandardCharsets.US_ASCII).equals("SRTQA001")) throw new IllegalArgumentException("bad header");
            for (int ordinal=0;; ++ordinal) {
                byte[] header=in.readNBytes(9);
                if (header.length==0) break;
                if (header.length!=9) throw new IllegalArgumentException("truncated case");
                int n=ByteBuffer.wrap(header).order(ByteOrder.LITTLE_ENDIAN).getInt();
                long[] keys=vector(in,n), expected=vector(in,n);
                StringBuilder row=new StringBuilder().append(ordinal);
                for (int i=0;i<METHODS.length;++i) {
                    long[] data=keys.clone();
                    String got=METHODS[i].apply(data);
                    if (!got.equals(LABELS[header[4+i]]) || !Arrays.equals(data,expected))
                        throw new AssertionError("case "+ordinal+" method "+i+" route "+got);
                    row.append(',').append(got);
                }
                System.out.println(row);
            }
        }
    }
}
