"""Run the official binary Sort Benchmark toolchain on four fresh record streams."""
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import os
import platform
import re
import subprocess
import tarfile
from urllib.request import urlretrieve

from common import WORKLOADS, rows, sha, table


def build_and_validate(build, output, cache):
    upstream = WORKLOADS / "sort-benchmark"
    spec = spec_from_file_location("sort_benchmark_source", upstream / "run.py")
    tools = module_from_spec(spec)
    spec.loader.exec_module(tools)
    build.mkdir(exist_ok=True, parents=True)
    files = output / "records"
    files.mkdir(exist_ok=True)
    archive = cache or build / "gensort-1.5.tar.gz"
    if not archive.exists():
        if cache:
            raise FileNotFoundError(cache)
        urlretrieve(tools.URL, archive)
    if sha(archive) != tools.ARCHIVE_SHA:
        raise ValueError("invalid gensort archive")
    with tarfile.open(archive) as tar:
        tar.extractall(build, filter="data")
    bin_dir = build / "gensort-1.5"
    flags = "-O3 -Wall" + (" -Dfopen64=fopen" if platform.system() == "Darwin" else "")
    subprocess.run(["make", "-B", "USE_SUMP_PUMP=0", "CFLAGS=" + flags, "all"],
                   env=dict(os.environ, LC_ALL="C"), cwd=bin_dir, check=True, stdout=subprocess.DEVNULL)
    n = 65_536
    outcomes, receipts = [], []
    prior = {(int(r["offset"]), int(r["n"])) for r in rows(upstream / "observations.csv")}
    stages = (("discovery", 4_296_015_872), ("confirmation", 281_474_977_759_232))
    for stage, offset in stages:
        if any(start < offset + n and offset < start + size for start, size in prior):
            raise ValueError("record range overlaps an earlier experiment")
        prior.add((offset, n))
        for dist in ("uniform", "skewed"):
            ident = f"gensort-{dist}-{offset}"
            inp, expected = (files / (ident + suffix) for suffix in (".bin", ".sorted.bin"))
            opts = ["-s"] if dist == "skewed" else []
            gen = subprocess.run([bin_dir / "gensort", *opts, "-c", f"-b{offset}", str(n), inp],
                                 text=True, capture_output=True, check=True)
            crc = gen.stderr.strip()
            if not re.fullmatch("[0-9a-fA-F]+", crc) or inp.stat().st_size != 100 * n:
                raise ValueError("wrong generator checksum or incomplete records")
            data = inp.read_bytes()
            records = [data[i:i + 100] for i in range(0, len(data), 100)]
            ordered = sorted(records, key=lambda record: record[:10])
            expected.write_bytes(b"".join(ordered))
            out = expected.read_bytes()
            copy = [out[i:i + 100] for i in range(0, len(out), 100)]
            if Counter(records) != Counter(copy) or any(a[:10] > b[:10] for a, b in zip(copy, copy[1:])):
                raise ValueError("payload conservation or 10-byte order failure")
            val = subprocess.run([bin_dir / "valsort", expected], capture_output=True, text=True, check=True)
            count = re.search(r"Records:\s*(\d+)", val.stderr)
            checked_crc = re.search(r"Checksum:\s*([\da-fA-F]+)", val.stderr)
            if not count or int(count[1]) != n or not checked_crc or int(checked_crc[1], 16) != int(crc, 16):
                raise ValueError("upstream validator count or checksum disagreed")
            outcomes.append(dict(id=ident, stage=stage, n=n, input=inp.relative_to(output),
                                 expected=expected.relative_to(output), input_sha256=sha(inp),
                                 expected_sha256=sha(expected), purpose="timing"))
            receipts.append(dict(id=ident, offset=offset, distribution=dist, records=n, bytes_per_record=100,
                                 generator_exit=gen.returncode, valsort_exit=val.returncode,
                                 generator_crc=crc, valsort_crc=checked_crc[1], complete_record_multiset="matched",
                                 equal_adjacent_keys=sum(a[:10] == b[:10] for a, b in zip(copy, copy[1:]))))
    table(output / "records.csv", "id stage n input expected input_sha256 expected_sha256 purpose", outcomes)
    table(output / "record-checks.csv",
          "id offset distribution records bytes_per_record generator_exit valsort_exit generator_crc valsort_crc complete_record_multiset equal_adjacent_keys",
          receipts)
