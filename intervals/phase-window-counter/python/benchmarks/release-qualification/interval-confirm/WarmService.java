import java.nio.file.Files;
import java.nio.file.Path;

/** Repeated requests within the same JVM, with fresh timed fixtures. */
public final class WarmService {
    public static void main(String[] args) throws Exception {
        Path scratch = Files.createTempFile("interval-prewarm-", ".csv");
        try {
            for (int i = 0; i < 2; i++) {
                AnchorBench.main(new String[]{args[0], scratch.toString()});
            }
            AnchorBench.main(new String[]{args[1], args[2]});
        } finally {
            Files.deleteIfExists(scratch);
        }
    }
}
