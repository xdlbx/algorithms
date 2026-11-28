"""Reproduce the scaled, single-thread Sort Benchmark record comparison."""

import argparse
import csv
import hashlib
import os
import platform
import random
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(
    p for p in HERE.parents if (p / "sorting/exact-slot-sort/cpp/sort.hpp").is_file()
)
ARCHIVE_SHA = "7f7573783d8298cef3dd4aa1db8225c914de1a0cfed283965ea20b69838a67ad"
URL = "https://www.ordinal.com/try.cgi/gensort-1.5.tar.gz"
METHODS = (
    "std-records",
    "pdq-records",
    "radix-records",
    "std-prefix",
    "highway-prefix",
    "exact-slot-sort",
    "one-spill-sort",
    "twin-bucket-sort",
    "any-spacing-pair-sort",
    "mean-width-pair-sort",
)


def command(args, **kwargs):
    return subprocess.run(args, check=True, text=True, capture_output=True, **kwargs)


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    scratch = args.scratch.resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    archive = scratch / "gensort-1.5.tar.gz"
    if not archive.exists():
        command(["curl", "--fail", "--location", "--retry", "3", URL, "-o", archive])
    if digest(archive) != ARCHIVE_SHA:
        raise ValueError("gensort source checksum mismatch")
    command(["tar", "-xzf", archive, "-C", scratch])
    upstream = scratch / "gensort-1.5"
    flags = "-O3 -Wall" + (" -Dfopen64=fopen" if platform.system() == "Darwin" else "")
    command(["make", "-B", "USE_SUMP_PUMP=0", "CFLAGS=" + flags, "all"], cwd=upstream)
    executable = scratch / "records"
    pdq = scratch / "pdqsort.h"
    if not pdq.exists():
        command(
            [
                "curl",
                "--fail",
                "--location",
                "--retry",
                "3",
                "https://raw.githubusercontent.com/orlp/pdqsort/b1ef26a55cdb60d236a5cb199c4234c704f46726/pdqsort.h",
                "-o",
                pdq,
            ]
        )
    if (
        digest(pdq)
        != "1916aff237fc7ecc638dec6397662334552a1b6f823fa65011a8dfe831237fc0"
    ):
        raise ValueError("pdqsort source checksum mismatch")
    highway = ROOT / "sorting/exact-slot-sort/cpp/benchmarks/vq"
    source = highway / "highway-1.4.0.tar.gz"
    if (
        digest(source)
        != "36f672ab48ddb3c8555e9e89e16fe400cd7d16c6eb455a1a3d0c146a63ababdc"
    ):
        raise ValueError("Highway source checksum mismatch")
    command(["tar", "-xzf", source, "-C", scratch])
    command(["sh", highway / "build.sh", scratch / "highway-1.4.0", scratch / "vq"])
    tune = (
        "-mcpu=native"
        if platform.machine() in ("arm64", "aarch64")
        else "-march=native"
    )
    command(
        [
            os.environ.get("CXX", "clang++"),
            "-std=c++20",
            "-O3",
            "-DNDEBUG",
            tune,
            "-I",
            ROOT,
            "-I",
            scratch,
            HERE / "records.cpp",
            scratch / "vq/libexternal_vq.a",
            "-o",
            executable,
        ]
    )
    inp, out = scratch / "records.in", scratch / "records.out"
    # These direct checks force collisions in the packed prefix, final key bytes,
    # and entire official key; distinct payloads must survive in each case.
    for n in [0, 1, 2, 257, 1025]:
        rng = random.Random(879 + n)
        inp.write_bytes(
            b"".join(
                bytes(8) + rng.randrange(11).to_bytes(2, "big") + rng.randbytes(90)
                for _ in range(n)
            )
        )
        for method in METHODS:
            command([executable, method, inp, out])
    args.results.mkdir(parents=True, exist_ok=True)
    with (args.results / "observations.csv").open("w") as fp:
        writer = csv.writer(fp)
        writer.writerow(
            (
                "distribution",
                "n",
                "offset",
                "method",
                "ns",
                "route",
                "input_sha256",
                "generator_checksum",
                "validator_checksum",
                "validator_records",
                "validator_errors",
            )
        )
        for n in (65536, 1000000):
            for distribution in ("uniform", "skewed"):
                for offset in (0, 2000000, 4000000):
                    options = ["-s"] if distribution == "skewed" else []
                    check = command(
                        [
                            upstream / "gensort",
                            *options,
                            "-c",
                            f"-b{offset}",
                            str(n),
                            inp,
                        ]
                    ).stderr.strip()
                    if not re.fullmatch("[0-9a-fA-F]+", check):
                        raise ValueError(check)
                    sha = digest(inp)
                    methods = list(METHODS)
                    random.Random(n + offset + len(distribution)).shuffle(methods)
                    for method in methods:
                        ns, route = (
                            command([executable, method, inp, out])
                            .stdout.strip()
                            .split(",")
                        )
                        validation = command([upstream / "valsort", out]).stderr
                        count = re.search(r"Records:\s*(\d+)", validation)
                        crc = re.search(r"Checksum:\s*([0-9a-fA-F]+)", validation)
                        if (
                            not count
                            or int(count[1]) != n
                            or not crc
                            or int(crc[1], 16) != int(check, 16)
                        ):
                            raise ValueError(validation)
                        writer.writerow(
                            [
                                distribution,
                                n,
                                offset,
                                method,
                                ns,
                                route,
                                sha,
                                check,
                                crc[1],
                                n,
                                0,
                            ]
                        )
                        fp.flush()
                    print(n, distribution, offset, flush=True)


if __name__ == "__main__":
    run()
