"""Build four flag combinations, shuffle their order, and verify matched input hashes."""

import csv
from hashlib import sha256
from pathlib import Path
from random import Random
import os, platform, subprocess, sys

here = Path(__file__).resolve().parent
shared = here.parents[2] / "exact-slot-sort/cpp/benchmarks"
lock = here.parents[2] / "exact-slot-sort/python/benchmarks/with_timing_lock.py"
profiles = ("O2-generic", "O2-native", "O3-generic", "O3-native")


def call(args, **kwargs):
    subprocess.run(list(map(str, args)), check=True, **kwargs)


def timed(build, fixtures, output):
    for row in csv.DictReader((fixtures / "manifest.csv").open()):
        data = (fixtures / row["path"]).read_bytes()
        if len(data) != 8 * int(row["n"]) or sha256(data).hexdigest() != row["sha256"]:
            raise ValueError(row["path"])
    rng = Random(85019)
    with output.open("w") as dest:
        dest.write(
            "profile,family,n,rep,method,elapsed_ns,route,width,certified_path,method_order\n"
        )
        dest.flush()
        for rep in range(9):
            order = list(profiles)
            rng.shuffle(order)
            for profile in order:
                call(
                    [build / profile, fixtures, profile, rep, rng.getrandbits(64)],
                    stdout=dest,
                )


def main():
    if len(sys.argv) == 5 and sys.argv[1] == "--timed":
        timed(*(Path(x) for x in sys.argv[2:]))
        return
    if len(sys.argv) != 4:
        raise SystemExit("run.py fixture-dir build-dir output.csv")
    fixtures, build, output = (Path(p).resolve() for p in sys.argv[1:])
    build.mkdir(parents=True, exist_ok=True)
    archive = shared / "vq/highway-1.4.0.tar.gz"
    call(["tar", "-xzf", archive, "-C", build])
    call(["sh", shared / "vq/build.sh", build / "highway-1.4.0", build / "vq"])
    cxx = os.environ.get("CXX", "clang++")
    call([cxx, "--version"])
    for profile in profiles:
        opt, tune = profile.split("-")
        cpu = (
            ("-mcpu=" + tune)
            if platform.machine() in ("arm64", "aarch64")
            else ("-march=native" if tune == "native" else "-march=x86-64")
        )
        flags = [
            "-std=c++20",
            "-" + opt,
            "-DNDEBUG",
            cpu,
            "-D_LIBCPP_ENABLE_CXX20_REMOVED_TYPE_TRAITS",
        ]
        call(
            [
                cxx,
                *flags,
                here / "study.cpp",
                build / "vq/libexternal_vq.a",
                "-o",
                build / profile,
            ]
        )
        call([cxx, *flags, "-S", here / "study.cpp", "-o", build / (profile + ".s")])
    call(
        [
            cxx,
            "-std=c++20",
            "-O2",
            "-fsanitize=undefined,address",
            here / "check.cpp",
            "-o",
            build / "check",
        ]
    )
    call([build / "check"])
    call(
        [
            sys.executable,
            lock,
            sys.executable,
            Path(__file__).resolve(),
            "--timed",
            build,
            fixtures,
            output,
        ]
    )


if __name__ == "__main__":
    main()
