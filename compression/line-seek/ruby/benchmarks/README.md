# Reproduce Line Seek discovery

The timed entry point takes a zero-based starting line and count and returns a binary Ruby string. The reader starts from an open archive. The CSVs also record archive construction from a prepared fixture and one open-and-query observation per method and fixture. [Frozen protocol](PROTOCOL.md) · [Raw worker A](results/A.csv) · [Raw worker B](results/B.csv) · [Fixture decisions](results/summary.csv)

## Dependencies

The published measurements used Apple M1 Pro, macOS 15.7.7, Apple Clang 17, CRuby 4.0.6 with JIT disabled, and the Fiddle 1.1.8 bridge to native codecs. All methods used the same Ruby process, binary inputs and return representation. Use Zstandard 1.5.7 at `f8745da6ff1ad1e7bab384bd1f9d742439278e99` and the HTSlib 1.22.1 release at `c1f35d67dd5ff1e226d94abe7b850f28c60f5910`. Build dependencies outside the checkout. [Zstandard sources](https://github.com/facebook/zstd/tree/v1.5.7) · [HTSlib source release](https://github.com/samtools/htslib/releases/tag/1.22.1)

```sh
# Set ZSTD and HTS to the absolute paths of the extracted source directories.
make -C "$ZSTD/lib" libzstd.a
(cd "$HTS" && ./configure --disable-libcurl --disable-bz2 --disable-lzma --without-libdeflate)
make -C "$HTS" libhts.a bgzip

# Run this and the next commands from the repository root on macOS.
mkdir -p /tmp/line-seek-study
B="$PWD/compression/line-seek/ruby/benchmarks"
export LINE_SEEK_CODECS=/tmp/line-seek-study/codecs.dylib
sh "$B/build-codecs.sh" "$ZSTD" "$HTS" "$LINE_SEEK_CODECS"
ruby "$B/test_discovery.rb" "$HTS/bgzip"
```

## Public workload

Download `HDFS_v1.zip` and check its upstream MD5 `76a24b4d9a6164d543fb275f89773260`. Extract only the first 262,144 LF-delimited binary lines of `HDFS.log`. Keep the raw logs outside the repository. The independent Blue Gene/L confirmation workload remains sealed. [Loghub term and source record](https://zenodo.org/records/8196385) · [Loghub project](https://github.com/logpai/loghub) · [Loghub paper](https://arxiv.org/abs/2008.06448)

```sh
cd /tmp/line-seek-study
# Put the verified HDFS_v1.zip in this directory.
mkdir -p discovery results
python3 - <<'PY'
from itertools import islice
from pathlib import Path
from zipfile import ZipFile

with ZipFile("HDFS_v1.zip") as archive, archive.open("HDFS.log") as log:
    for fixture in range(8):
        lines = list(islice(log, 32768))
        assert len(lines) == 32768
        Path(f"discovery/{fixture}.log").write_bytes(b"".join(lines))
PY
shasum -a 256 -c "$B/fixtures.sha256"
ruby --disable-yjit "$B/discover.rb" discovery worker-A "$HTS/bgzip" A results/A.csv
ruby --disable-yjit "$B/discover.rb" discovery worker-B "$HTS/bgzip" B results/B.csv
python3 "$B/summarize.py" results > results/summary.csv
```

Each CSV row contains the mean elapsed nanoseconds of four complete batches within one round. Each batch contains 128 reads. The paired decision uses the fastest eligible independent control in each round. The summary also names the control with the lowest fixture median, which can differ from the winner in an individual round. Then run `python3 "$B/build_paper.py"` from the checkout with ReportLab to rebuild the paper and chart from checked-in results.

## Formal check

From the checkout run `lean +leanprover/lean4:v4.36.0 -DwarningAsError=true compression/line-seek/LineSeek.lean`. The checker rejected two mutations in separate copies: replacing the physical line count with the LF count alone and moving every sparse checkpoint one row forward. The archive theorem assumes the codec has produced the original frame bytes and the internal frame boundaries end at LF. The executable tests exercise the codec and adapters with actual bytes.
