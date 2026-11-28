"""Build NASA NPB IS, run the unchanged reference, and export a separate replay."""

import argparse
import csv
import hashlib
import os
import platform
import re
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = "https://www.nas.nasa.gov/assets/npb/NPB3.4.4.tar.gz"
DIGEST = "1ae219398e02a0a79ad51b7460fcffbf7b5df83a69d5d3d3a9dc2d8acf523549"
SIZES = {"S": 1 << 16, "W": 1 << 20, "A": 1 << 23}
CAPTURE = r"""
static int export_measured = 0;
static void export_u32le(const char *label, int iteration) {
    if (!export_measured) return;
    char filename[80];
    snprintf(filename, sizeof filename, "%c-%s-%02d.u32le", CLASS, label, iteration);
    FILE *out = fopen(filename, "wb");
    if (!out) { perror(filename); exit(2); }
    unsigned char block[4*4096];
    for (size_t i=0; i<(size_t)NUM_KEYS; ) {
        size_t n = NUM_KEYS-i > 4096 ? 4096 : NUM_KEYS-i;
        for (size_t j=0; j<n; j++) {
            unsigned int x = (unsigned int)key_array[i+j];
            for (int k=0;k<4;k++) block[4*j+k]=(unsigned char)(x>>(8*k));
        }
        if (fwrite(block, 4, n, out) != n) { perror(filename); exit(2); }
        i += n;
    }
    if (fclose(out)) { perror(filename); exit(2); }
}
"""


def checked_replace(source, needle, replacement):
    if source.count(needle) != 1:
        raise ValueError("Unexpected NASA source layout: " + needle)
    return source.replace(needle, replacement)


def instrument(source):
    for before, after in [
        ("void rank( int iteration )\n{", CAPTURE + "\nvoid rank( int iteration )\n{"),
        (
            "key_array[iteration+MAX_ITERATIONS] = MAX_KEY - iteration;",
            'key_array[iteration+MAX_ITERATIONS] = MAX_KEY - iteration;\n    export_u32le("input", iteration);',
        ),
        (
            "            if( key_rank != test_rank )",
            '            if (export_measured) printf("RANK,%c,%d,%d,%ld,%ld,%ld\\n", CLASS, iteration, (int)i, (long)test_index_array[i], (long)k, (long)test_rank);\n            if( key_rank != test_rank )',
        ),
        ("    timer_start( 0 );", "    export_measured = 1;\n    timer_start( 0 );"),
        (
            "    full_verify();",
            '    full_verify();\n    export_u32le("official-sorted", MAX_ITERATIONS);',
        ),
    ]:
        source = checked_replace(source, before, after)
    return source


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--build", type=Path, required=True)
    p.add_argument("--results", type=Path, default=HERE / "results")
    p.add_argument("--archive", type=Path)
    p.add_argument("--classes", nargs="+", choices=SIZES, default=list(SIZES))
    args = p.parse_args()
    build, results = args.build.resolve(), args.results.resolve()
    build.mkdir(parents=True, exist_ok=True)
    results.mkdir(parents=True, exist_ok=True)
    cap = build / "capture"
    cap.mkdir(exist_ok=True)
    repo = args.repo.resolve()
    lock = repo / "sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py"
    archive = args.archive.resolve() if args.archive else build / "NPB3.4.4.tar.gz"
    if not archive.exists():
        urllib.request.urlretrieve(URL, archive)
    if sha(archive) != DIGEST:
        raise ValueError("NASA archive SHA-256 mismatch")
    cc = os.environ.get("CC", "clang" if platform.system() == "Darwin" else "gcc")
    cflags = "-O3 -fopenmp"
    inc, libs = "", "-lm"
    if platform.system() == "Darwin":
        prefix = (
            os.environ.get("LIBOMP_PREFIX")
            or subprocess.check_output(
                ["brew", "--prefix", "libomp"], text=True
            ).strip()
        )
        cflags = "-O3 -Xpreprocessor -fopenmp"
        inc, libs = "-I" + prefix + "/include", "-L" + prefix + "/lib -lomp -lm"
    env = dict(os.environ, OMP_NUM_THREADS="1", OMP_DYNAMIC="FALSE")
    rankrows, manifests, official = [], [], []
    for mode in ["reference", "capture-build"]:
        base = build / mode
        with tarfile.open(archive, "r:gz") as tar:
            tar.extractall(base)
        omp = base / "NPB3.4.4/NPB3.4-OMP"
        cfg = (omp / "config/make.def.template").read_text()
        for name, val in {
            "CC": cc,
            "UCC": cc,
            "CFLAGS": cflags,
            "CLINKFLAGS": cflags,
            "C_INC": inc,
            "C_LIB": libs,
        }.items():
            cfg, n = re.subn(
                "^" + name + r"\s*=.*$", lambda _: name + " = " + val, cfg, flags=re.M
            )
            assert n == 1, name
        (omp / "config/make.def").write_text(cfg)
        source = omp / "IS/is.c"
        if mode != "reference":
            source.write_text(instrument(source.read_text()))
        for cls in args.classes:
            # make 3.81 can reuse an old class object when two short builds
            # write npbparams.h within the same filesystem timestamp tick.
            for stale in [
                omp / "IS/is.o",
                omp / "IS/npbparams.h",
                omp / f"bin/is.{cls}.x",
            ]:
                if stale.exists():
                    stale.unlink()
            subprocess.run(
                ["make", "-C", str(omp / "IS"), "CLASS=" + cls],
                check=True,
                env=env,
                stdout=subprocess.DEVNULL,
            )
            binary = omp / f"bin/is.{cls}.x"
            cmd = [str(binary)]
            if mode == "reference":
                cmd = [sys.executable, str(lock), *cmd]
            proc = subprocess.run(
                cmd, cwd=cap, env=env, text=True, capture_output=True, check=True
            )
            if not re.search(
                r"Verification\s*=\s*SUCCESSFUL", proc.stdout
            ) or not re.search(r"Number of available threads:\s*1\s", proc.stdout):
                raise RuntimeError(proc.stdout + proc.stderr)
            if not re.search(
                r"Size:\s*" + str(SIZES[cls]) + r"\s+\(class " + cls + r"\)",
                proc.stdout,
            ):
                raise RuntimeError("incorrect compiled class: " + proc.stdout)
            if mode == "reference":
                (results / f"official-{cls}.txt").write_text(proc.stdout)

                def value(field):
                    return re.search(re.escape(field) + r"\s*=\s*(\S+)", proc.stdout)[1]

                official.append(
                    [
                        cls,
                        SIZES[cls],
                        10,
                        1,
                        value("Time in seconds"),
                        value("Mop/s total"),
                        "SUCCESSFUL",
                    ]
                )
                print("official", *official[-1], flush=True)
            else:
                for line in proc.stdout.splitlines():
                    if line.startswith("RANK,"):
                        rankrows.append(line.split(",")[1:])
                if len([r for r in rankrows if r[0] == cls]) != 50:
                    raise ValueError("missing official partial ranks")
                for i in range(1, 12):
                    fn = (
                        f"{cls}-input-{i:02d}.u32le"
                        if i < 11
                        else f"{cls}-official-sorted-10.u32le"
                    )
                    file = cap / fn
                    if file.stat().st_size != 4 * SIZES[cls]:
                        raise ValueError(file)
                    manifests.append(
                        (
                            cls,
                            "input" if i < 11 else "final-output",
                            min(i, 10),
                            SIZES[cls],
                            fn,
                            sha(file),
                        )
                    )
                print(
                    "captured",
                    cls,
                    "10 inputs + final official output; 50 expected ranks",
                    flush=True,
                )
    for filename, fields, rows in [
        (
            "official.csv",
            "class,n,iterations,threads,reported_seconds,reported_mops,verification",
            official,
        ),
        ("expected-ranks.csv", "class,iteration,probe,index,key,strict_rank", rankrows),
        ("manifest.csv", "class,kind,iteration,n,file,sha256", manifests),
    ]:
        with (results / filename).open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(fields.split(","))
            w.writerows(rows)


if __name__ == "__main__":
    main()
