"""Differentially test the compiled record adapter, including its exact 80-bit ordering."""

import argparse
import os
import random
import subprocess
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from run import METHODS


def records(n, family):
    rng = random.Random(98103 + n)
    rows = []
    for i in range(n):
        if family == "prefix":
            key = (1 << 79) | ((i % 19) << 16) | rng.randrange(29)
        elif family == "suffix":
            key = ((1 << 64) - 1) << 16 | rng.randrange(1 << 16)
        elif family == "mixed":
            key = rng.getrandbits(80) if i % 4 else 0
        elif family == "constant":
            key = (1 << 80) - 1
        else:
            key = (n - i) << (80 - max(n.bit_length(), 1))
        payload = i.to_bytes(8, "big") + rng.randbytes(82)
        rows.append(key.to_bytes(10, "big") + payload)
    if family != "reverse":
        rng.shuffle(rows)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    executable = parser.parse_args().executable.resolve()
    env = {
        **os.environ,
        "ASAN_OPTIONS": "halt_on_error=1",
        "UBSAN_OPTIONS": "halt_on_error=1",
    }
    cases = calls = 0
    with TemporaryDirectory() as tmp:
        inp, out = Path(tmp) / "input", Path(tmp) / "output"
        for n in (0, 1, 2, 3, 7, 8, 9, 63, 64, 65, 127, 128, 129, 255, 256, 257, 1025):
            for family in ("prefix", "suffix", "mixed", "constant", "reverse"):
                rows = records(n, family)
                inp.write_bytes(b"".join(rows))
                expected_keys = sorted(row[:10] for row in rows)
                expected_records = Counter(rows)
                for method in METHODS:
                    subprocess.run(
                        [executable, method, inp, out],
                        check=True,
                        stdout=subprocess.DEVNULL,
                        env=env,
                    )
                    raw = out.read_bytes()
                    returned = [raw[i : i + 100] for i in range(0, len(raw), 100)]
                    if [r[:10] for r in returned] != expected_keys or Counter(
                        returned
                    ) != expected_records:
                        raise ValueError((method, n, family))
                    calls += 1
                cases += 1
        inp.write_bytes(bytes(99))
        if (
            subprocess.run(
                [executable, "std-records", inp, out], capture_output=True, env=env
            ).returncode
            == 0
        ):
            raise ValueError("accepted a truncated 100-byte record")
    print(
        f"{calls} complete differential comparisons on {cases} input arrays passed; truncated input rejected."
    )


if __name__ == "__main__":
    main()
