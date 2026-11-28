"""Run a separate five-way arithmetic comparison with pinned upstream libdivide."""

from hashlib import sha256
from pathlib import Path
from random import Random
import csv, os, platform, subprocess, sys
from urllib.request import urlopen
from run import call, here, lock

revision = "3816ea44bd530253beb76294591dffda258119cd"
digests = {
    "libdivide.h": "89f11326c42948f6baedbcd5adaa4a1a85b3d5188df937aba169eb976851290e",
    "LICENSE.txt": "524ffe6eed9d379255605a01076282517f8a41657c137fe00073e2c5659f4584",
}


def main():
    timed = len(sys.argv) == 5 and sys.argv[1] == "--timed"
    if not timed and len(sys.argv) != 4:
        raise SystemExit("libdivide_control.py fixture-dir build-dir output.csv")
    fixtures, build, out = (Path(x).resolve() for x in sys.argv[2 if timed else 1 :])
    binary = build / "libdivide-control"
    if timed:
        rng = Random(9732)
        for row in csv.DictReader((fixtures / "manifest.csv").open()):
            if (
                sha256((fixtures / row["path"]).read_bytes()).hexdigest()
                != row["sha256"]
            ):
                raise ValueError(row["path"])
        with out.open("w") as dest:
            dest.write(
                "profile,family,n,rep,method,elapsed_ns,route,width,certified_path,method_order\n"
            )
            dest.flush()
            for rep in range(9):
                call(
                    [binary, fixtures, "O3-native", rep, rng.getrandbits(64)],
                    stdout=dest,
                )
        return
    dep = build / "libdivide"
    dep.mkdir(parents=True, exist_ok=True)
    for name, h in digests.items():
        file = dep / name
        if not file.exists():
            with urlopen(
                f"https://raw.githubusercontent.com/ridiculousfish/libdivide/{revision}/{name}"
            ) as f:
                file.write_bytes(f.read())
        if sha256(file.read_bytes()).hexdigest() != h:
            raise ValueError(file)
    tune = (
        "-mcpu=native"
        if platform.machine() in ("arm64", "aarch64")
        else "-march=native"
    )
    call(
        [
            os.environ.get("CXX", "clang++"),
            "-std=c++20",
            "-O3",
            "-DNDEBUG",
            tune,
            "-DSTUDY_LIBDIVIDE",
            "-D_LIBCPP_ENABLE_CXX20_REMOVED_TYPE_TRAITS",
            "-I",
            dep,
            here / "study.cpp",
            "-o",
            binary,
        ]
    )
    call(
        [
            sys.executable,
            lock,
            sys.executable,
            Path(__file__).resolve(),
            "--timed",
            fixtures,
            build,
            out,
        ]
    )


if __name__ == "__main__":
    main()
