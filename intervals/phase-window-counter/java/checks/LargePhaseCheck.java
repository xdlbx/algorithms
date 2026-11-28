import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;
import research.algorithms.intervals.PhaseWindowCounter;

public final class LargePhaseCheck {
    public static void main(String[] args) throws Exception {
        byte[] bytes = Files.readAllBytes(Path.of(args[0]));
        long[] keys = new long[bytes.length / Long.BYTES];
        ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN).asLongBuffer().get(keys);
        long result = PhaseWindowCounter.count(
            keys, Long.parseUnsignedLong(args[1]), Integer.parseInt(args[2]));
        System.out.println(Long.toUnsignedString(result));
    }
}
