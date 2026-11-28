# Line Seek discovery protocol

An incident responder needs the original lines around an error in an archived log. `read_lines(first, count)` takes nonnegative, zero-based line indices. It clips at EOF and returns the original bytes, including LF or CRLF and a final unterminated line. Empty lines count and a terminal LF does not create another line.

## Candidate and controls

- Line Seek packs whole lines into frames of at most 256 KiB before compression. An oversize line forms its own frame. Frames of at least 256 rows store one decoded byte offset per 32 rows, excluding the implicit zero. Compare the same framing with no sparse offsets and 2,048-line fixed framing with 32-row offsets as ablations.
- Use upstream seekable Zstandard at 64, 128, 256, 512, 1,024 and 2,048 KiB fixed byte frames. Use an independent global sparse row index to locate the byte window. Try strides 16, 32 and 64 with each size. Compare real BGZF with its standard compressed-block index and those same row index strides. Use an indexed uncompressed file as a speed and space reference. All methods start from binary files and return materialized Ruby strings.
- Charge the entire archive and every on-disk index byte against 110% of that fixture's single-frame Zstandard level 3 size. Zstandard uses level 3 throughout. Use the default BGZF level and summarize actual sizes even for methods outside the cap.

## Discovery and confirmation

Use the first eight consecutive 32,768-line chunks of HDFS v1 in discovery and Blue Gene/L in confirmation, with each chunk one independent archive and fixture. The downloaded HDFS archive must match Loghub's published MD5. Pin chunk SHA-256 before timing. Confirmation inputs remain untouched until the discovery rule passes.

For each fixture make 64 deterministic starts with Ruby's MT19937 `Random.new(87234 + fixture)`, taking `rand(32768 - 31)` each time. Query each start at lengths 1 and 32, alternating lengths in one batch. Check every method and every query byte-for-byte against a binary LF line split before timing. Also test empty, blank, CRLF, mixed encoding, final unterminated, oversize and cross-frame inputs. Record archive build time plus open-and-query time separately. The speed gate only covers the open-archive batch on a warm filesystem. Allow the codecs' normal buffer reuse without adding a query-result cache.

Use two fresh Ruby processes. In each, randomize method order in each of nine paired rounds and measure four consecutive full batches per sample with the monotonic clock. Compare the candidate with the fastest eligible independent control in each paired round, separately per fixture. A candidate must have a median candidate/control ratio no greater than 0.90 across all matched rounds in each worker and a fixture median strictly below 1 in all eight fixtures. A candidate exceeding the cap on any fixture fails. A fixture with no eligible independent alternative cannot qualify. Treat alternate line-framing modes as ablations and report them alongside the controls. Preserve all raw timings. A discovery miss keeps confirmation sealed. A pass only justifies independent confirmation.

[Loghub datasets and attribution](https://zenodo.org/records/8196385) · [Seekable Zstandard format](https://github.com/facebook/zstd/tree/v1.5.7/contrib/seekable_format) · [HTSlib BGZF](https://www.htslib.org/doc/bgzip.html)
