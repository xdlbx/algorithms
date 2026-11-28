"""Generate official PBBS streams and position-disjoint held-out windows."""
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
from itertools import islice
import os
from pathlib import Path
import shutil
import subprocess

from common import WORKLOADS, key_files, key_record, load_words, rows, sha, slot_route, table

PBBS = "3932578095bb73a2b5dbf8102ed5ebe3f5041b19"
PARLAY = "f8e38c71efc209ff60cf31bce3723e74d3730832"


def build_reference(build, cache):
    up = build / "upstream"
    if not up.exists():
        if cache:
            up.symlink_to(cache.resolve(), target_is_directory=True)
        else:
            subprocess.run(["git", "init", "--quiet", up], check=True)
            def git(*args):
                subprocess.run(["git", "-C", up, *args], check=True)
            git("remote", "add", "origin", "https://github.com/cmuparlay/pbbsbench.git")
            git("sparse-checkout", "init", "--cone")
            git("sparse-checkout", "set", "benchmarks/integerSort", "testData/sequenceData", "common", "docs/benchmarks")
            git("fetch", "--depth=1", "--filter=blob:none", "origin", PBBS)
            git("checkout", "--quiet", "--detach", PBBS)
            git("submodule", "update", "--init", "--depth=1", "--", "parlaylib")
    for checkout, expected in ((up, PBBS), (up / "parlaylib", PARLAY)):
        head = subprocess.check_output(["git", "-C", checkout, "rev-parse", "HEAD"], text=True).strip()
        if head != expected:
            raise ValueError(f"incorrect upstream revision in {checkout}")
        subprocess.run(["git", "-C", checkout, "diff", "--quiet", "HEAD", "--"], check=True)
    shutil.copy2(WORKLOADS / "pbbs/src/build.sh", build / "src/build.sh")
    subprocess.run(["bash", build / "src/build.sh"], check=True)


def generate(build, out, cache=None, reuse=False):
    upstream = WORKLOADS / "pbbs"
    spec = spec_from_file_location("pbbs_pack", upstream / "src/prepare.py")
    helper = module_from_spec(spec)
    spec.loader.exec_module(helper)
    for sub in ("bin", "data", "src", "logs"):
        (build / sub).mkdir(parents=True, exist_ok=True)
    if not reuse:
        build_reference(build, cache)
    pins = {(r["generator"], int(r["n"])): r for r in rows(upstream / "results/fixtures.csv")}
    receipts, records = [], []
    env = dict(os.environ, PARLAY_NUM_THREADS="1")
    for gen in ("randomSeq", "exptSeq"):
        for domain, start, n in ((10**6, 0, 10**6), (10**7, 0, 10**7), (10**7, 8*10**6, 10**6)):
            full = f"{gen}-{domain}"
            stem = full + (f"-window-{start}-{n}" if start else "")
            ident = "pbbs-" + stem
            src, oracle = (build / "data" / (stem + suffix) for suffix in (".txt", ".sorted.txt"))
            if start:
                with (build / "data" / (full + ".txt")).open("rb") as parent, src.open("wb") as sub:
                    sub.write(parent.readline())
                    sub.writelines(islice(parent, start, start + n))
            elif not reuse:
                subprocess.run([build / "bin" / gen, "-t", "int", str(n), src], env=env, check=True)
            if start or not reuse:
                with (build / "logs" / (stem + ".log")).open("w") as log:
                    subprocess.run([build / "bin/serialRadixSort", "-r", "1", "-b", str((domain-1).bit_length()),
                                    "-o", oracle, src], env=env, stdout=log, check=True)
            validator = subprocess.run([build / "bin/isortCheck", src, oracle], env=env, check=True)
            inp, expected = key_files(out, ident)
            helper.pack(src, inp, n)
            helper.pack(oracle, expected, n)
            route, _ = slot_route(load_words(inp, 64))
            stage = "confirmation" if start else ("discovery" if n == 10**6 else "reference")
            record = key_record(out, ident, "pbbs", stage, n, "correctness" if n == 10**7 else "timing", route)
            ih, oh = sha(src), sha(oracle)
            pin = pins[gen, domain]
            if start:
                parent_input, _ = key_files(out, "pbbs-" + full)
                with parent_input.open("rb") as stream:
                    stream.seek(8 * start)
                    span = stream.read(8 * n)
                if hashlib.sha256(span).hexdigest() != record["input_sha256"]:
                    raise ValueError("slice differs from pinned full input")
            elif (ih, oh, record["input_sha256"], record["expected_sha256"]) != (
                    pin["pbbs_input_sha256"], pin["pbbs_output_sha256"], pin["u64le_input_sha256"], pin["u64le_output_sha256"]):
                raise ValueError("official PBBS digests disagree")
            records.append(record)
            receipts.append(dict(id=ident, generator=gen, parent_n=domain, parent_sha256=pin["u64le_input_sha256"],
                                 first_index=start, n=n, radix_bits=(domain-1).bit_length(),
                                 official_text_input_sha256=ih, official_text_sorted_sha256=oh,
                                 serial_radix_exit=0, isort_check_exit=validator.returncode))
            print("PBBS fixture and checker passed", ident, flush=True)
    table(out / "pbbs-checks.csv",
          "id generator parent_n parent_sha256 first_index n radix_bits official_text_input_sha256 official_text_sorted_sha256 serial_radix_exit isort_check_exit",
          receipts)
    return records
