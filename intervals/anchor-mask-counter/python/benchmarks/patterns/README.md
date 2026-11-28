# Tests of the survivor-mask construction

For each bit pattern on d candidate phases, the tests construct a sorted prefix of 2 + 2d keys at capacity one. Its count equals the population count of the pattern. Appending the same two-key probe for position r produces the requested bit as a zero-or-one count. At fixed width and d, all patterns have the same origin, prefix length and probe coordinates. [Lean construction and lower bound](../../../AnchorMaskCounter.lean)

| Profile | Masks tested | Geometry |
|---|---|---|
| Small universe | Every mask for d = 1 through 10 | Width 17, unshifted coordinates. The oracle also checks every phase by direct bucket occupancy. |
| Translated high coordinates | Every mask for d = 1 through 10 | Width 257, coordinates near the largest uint64. The anchor crosses residue zero for d ≥ 2. |
| Full 64-bit mask | Six boundary masks and 128 seeded random masks | A large width chosen so the full construction fits uint64. Tests include all bits set, zero, alternating bits and a lone top bit. |

Each pattern is tested once as a prefix and once for each single-bit probe. The Python, Java, Rust and Ruby public counters check 49,670 cases each, giving 198,680 returned counts. Direct integer bucket assignment independently checks the prefix phase set. For wide grids the initial pair restricts this oracle to d candidates. The [results](checks.csv) contain SHA-256 digests of the exact big-endian fixture stream and the ordered one-byte answers for every profile. These checks record correctness and do not measure elapsed time.

Run from this directory with Python 3.10 or newer, Java 17 or newer, Rust with 2021 edition support, and Ruby. The default executable names are python3, javac, java, rustc and ruby. The drivers also accept JAVAC, JAVA, RUSTC and RUBY environment overrides. Fixtures and compiled readers are written to a temporary directory.

~~~sh
python3 check.py
~~~

The [generator and oracle](check.py) call the Python implementation directly and the other three through small [Java](PatternReader.java), [Rust](pattern_reader.rs) and [Ruby](pattern_reader.rb) readers. The input stream consists of an unsigned 64-bit width, a 32-bit key count and that many unsigned 64-bit coordinates per case, all big-endian.
