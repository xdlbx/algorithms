"""Check both interval counters in their four public runtimes against independent exact answers."""
from array import array
import csv
from hashlib import sha256
from itertools import combinations_with_replacement
import os
from pathlib import Path
from random import Random
import runpy
from struct import Struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PHASE = HERE.parents[2]
ANCHOR = PHASE.parent / "anchor-mask-counter"
sys.path[:0] = [str(PHASE / "python"), str(ANCHOR / "python")]
from phase_window_counter import count as phase_count
from anchor_mask_counter import count as anchor_count

U = 2**64 - 1
N = 2**20
SEED = 20261128
HEADER = Struct(">QII")
U32 = Struct(">I")
ANSWER = Struct(">QQ")


def legal(keys, w, cap, phase):
    """Count directly how many sorted keys map to each integer bin, including negative bins."""
    previous, count = None, 0
    for x in keys:
        current = (x - phase) // w
        count = count + 1 if previous == current else 1
        if count > cap:
            return False
        previous = current
    return True


def exhaustive_answer(keys, w, cap):
    return sum(legal(keys, w, cap, p) for p in range(w))


def event_answer(keys, w, cap):
    # A single key's bin changes exactly as the phase steps from its residue to its residue+1.
    changes = sorted({0, w, *(x % w + 1 for x in keys)})
    return sum((b - a) * legal(keys, w, cap, a) for a, b in zip(changes, changes[1:]))


def small():
    for n in range(7):
        for shape in combinations_with_replacement(range(5), n):
            for shift in (0, U - 4):
                keys = tuple(x + shift for x in shape)
                for w in range(1, 8):
                    for cap in range(1, n + 2):
                        answer = exhaustive_answer(keys, w, cap)
                        assert event_answer(keys, w, cap) == answer
                        yield w, cap, answer, keys


def irregular():
    rng = Random(SEED)
    # Thresholds at one machine word, signed boundary, and maximum legal width.
    widths = (1, 2, 7, 31, 63, 64, 65, 66, 127, 128, 257, 65537, 2**32 + 1,
              2**63 - 1, 2**63, 2**63 + 1, U - 1, U)
    for trial in range(210):
        n = rng.randrange(2, 65)
        kind = trial % 6
        if kind == 0:
            keys = sorted(rng.getrandbits(64) for _ in range(n))
        elif kind == 1:
            keys = sorted(U - rng.randrange(129) for _ in range(n))
        elif kind == 2:
            keys = sorted(2**63 + rng.randrange(-128, 129) for _ in range(n))
        elif kind == 3:
            keys = sorted(rng.choice((0, 1, 63, 64, 65, 2**63 - 1, 2**63, U - 1, U)) for _ in range(n))
        elif kind == 4:
            keys = sorted(rng.choice((0, 1)) * (U - 64) + rng.randrange(65) for _ in range(n))
        else:
            keys = sorted(rng.randrange(1025) for _ in range(n))
        for w in widths:
            for cap in sorted({1, 2, n - 1, n, n + 1, rng.randint(1, n)}):
                answer = event_answer(keys, w, cap)
                if w <= 65:
                    assert exhaustive_answer(keys, w, cap) == answer
                yield w, cap, answer, keys



def boundary_pairs():
    for w in (1, 2, 63, 64, 65, 66, 127, 128, 129, 2**32, 2**63-1, 2**63, U-1, U):
        for keys in ((), (0,), (2**63,), (U,)):
            for cap in (1, 2, 2**31-1):
                yield w, cap, w, keys
        for gap in sorted({d for d in (0, 1, 2, 62, 63, 64, 65, w-1, w, w+1) if d <= U}):
            starts = {0, 1, max(0, w-2), w-1, w, 2**63-1, 2**63, U-gap}
            for x in sorted(a for a in starts if a+gap <= U):
                keys = (x, x+gap)
                for cap in (1, 2, 2**31-1):
                    expected = min(w, gap) if cap == 1 else w
                    assert event_answer(keys, w, cap) == expected
                    yield w, cap, expected, keys


def millions():
    original = runpy.run_path(str(HERE.parent / "large-inputs/check.py"))
    for name, w, cap, expected, values in original["cases"](N):
        yield name, (w, cap, expected, array("Q", values))
    rng = Random(SEED)
    w = 263
    # Independent positive random increments greater than w keep every bin at occupancy one.
    keys = array("Q", [0])
    for _ in range(N - 1):
        keys.append(keys[-1] + w + rng.randrange(2*w))
    offset = U - keys[-1]
    yield "irregular-spaced-near-max", (w, 1, w, array("Q", (x + offset for x in keys)))
    # Capacity n-1: one boundary separating min and max is necessary and sufficient.
    offsets = sorted(rng.randrange(1, 2**23) for _ in range(N - 2))
    keys = array("Q", [U - 2**23])
    keys.extend(U - 2**23 + x for x in offsets)
    keys.append(U)
    yield "irregular-tight-near-max-huge-width", (U, N - 1, 2**23, keys)
    # At least cap+1 identical high coordinates force a shared bin at every phase.
    yield "all-equal-at-uint64-max", (U, N - 1, 0, array("Q", [U]) * N)
    # Alternating distance 65/large pairs: legal residues of every short pair coincide.
    w = 257
    yield "first-unanchorable-gap-65", (w, 1, 65, array("Q", (4*w*(i//2) + (200, 265)[i%2] for i in range(N))))


def compile_readers(work):
    java, javac = os.getenv("JAVA", "java"), os.getenv("JAVAC", "javac")
    rustc = os.getenv("RUSTC", "rustc")
    subprocess.run([javac, "-d", work, PHASE/"java/PhaseWindowCounter.java",
                    ANCHOR/"java/AnchorMaskCounter.java", HERE/"CorpusReader.java"], check=True)
    link = []
    for leaf in (PHASE, ANCHOR):
        mod = leaf.name.replace("-", "_")
        lib = work / ("lib" + mod + ".rlib")
        subprocess.run([rustc, "--edition=2021", "-O", "--crate-type=lib", "--crate-name", mod,
                        leaf/"rust/src/lib.rs", "-o", lib], check=True)
        link.extend(("--extern", f"{mod}={lib}"))
    binary = work / "reader"
    subprocess.run([rustc, "--edition=2021", "-O", HERE/"reader.rs", *link, "-o", binary], check=True)
    return {"java": [java, "-cp", work, "CorpusReader"], "rust": [binary],
            "ruby": [os.getenv("RUBY", "ruby"), HERE/"reader.rb"]}


def check_group(work, commands, family, records, million=False):
    expected = bytearray()
    smallest, largest, positive, zero = None, 0, 0, 0
    fixture = work / "fixture.bin"
    with fixture.open("wb") as f:
        f.write(U32.pack(0))
        for w, cap, oracle, keys in records:
            n = len(keys)
            assert 1 <= w <= U and cap >= 1 and 0 <= oracle <= w
            assert all(a <= b for a, b in zip(keys, keys[1:])) and (not n or 0 <= keys[0] <= keys[-1] <= U)
            as_list = keys.tolist() if isinstance(keys, array) else list(keys)
            actual = (phase_count(as_list, w, cap), anchor_count(as_list, w, cap))
            if actual != (oracle, oracle):
                raise AssertionError((family, n, w, cap, oracle, actual))
            if as_list != list(keys):
                raise AssertionError((family, "Python mutated its input"))
            expected.extend(ANSWER.pack(oracle, oracle))
            f.write(HEADER.pack(w, cap, n))
            be = array("Q", keys)
            if be.itemsize != 8:
                raise RuntimeError("uint64 array unavailable")
            if sys.byteorder == "little":
                be.byteswap()
            f.write(be.tobytes())
            smallest = n if smallest is None else min(smallest, n)
            largest = max(largest, n)
            positive += oracle > 0
            zero += oracle == 0
        total = positive + zero
        assert total and len(expected) == total * ANSWER.size
        f.seek(0)
        f.write(U32.pack(total))
    for name, command in commands.items():
        answers = subprocess.check_output([*command, fixture])
        if answers != expected:
            for idx, (found, want) in enumerate(zip(ANSWER.iter_unpack(answers), ANSWER.iter_unpack(expected))):
                if found != want:
                    raise AssertionError((name, family, idx, found, want))
            raise AssertionError((name, family, len(answers), len(expected)))
    key_digest = ""
    if million:
        be.byteswap()  # big endian to the key-only little-endian fixture convention
        key_digest = sha256(be.tobytes()).hexdigest()
    print(f"{family}: {total:,} cases × two algorithms × {len(commands)+1} languages", flush=True)
    return dict(family=family, cases_per_implementation=total, min_n=smallest, max_n=largest,
                zero_answers=zero, positive_answers=positive, width=w if million else "", capacity=cap if million else "",
                expected=oracle if million else "", keys_u64le_sha256=key_digest, fixture_sha256=sha256(fixture.read_bytes()).hexdigest(),
                answer_pairs_sha256=sha256(expected).hexdigest(), python="pass", java="pass", rust="pass", ruby="pass")


def main():
    with TemporaryDirectory() as d:
        work = Path(d)
        commands = compile_readers(work)
        rows = [check_group(work, commands, "small-exhaustive-translated", small()),
                check_group(work, commands, "seeded-irregular-and-boundaries", irregular()),
                check_group(work, commands, "one-and-two-key-machine-boundaries", boundary_pairs())]
        for family, data in millions():
            rows.append(check_group(work, commands, family, [data], True))
    with (HERE / "checks.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with (HERE.parent / "large-inputs/checks.csv").open(newline="") as f:
        established = {r["family"]: r["input_sha256"] for r in csv.DictReader(f)}
    observed = {r["family"]: r["keys_u64le_sha256"] for r in rows if r["family"] in established}
    if observed != established:
        raise AssertionError("the six replay fixtures differ from the original key-only byte digests")
    total = sum(r["cases_per_implementation"] for r in rows)
    with (HERE / "implementations.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("algorithm", "language", "cases", "million_key_cases", "implementation", "source_sha256"))
        for leaf in (PHASE, ANCHOR):
            module = leaf.name.replace("-", "_")
            cls = "".join(s.title() for s in leaf.name.split("-"))
            for lang, rel in (("python", f"python/{module}.py"), ("java", f"java/{cls}.java"),
                              ("rust", "rust/src/lib.rs"), ("ruby", f"ruby/lib/{module}.rb")):
                writer.writerow((leaf.name, lang, total, sum(r["min_n"] == N for r in rows),
                                 rel, sha256((leaf / rel).read_bytes()).hexdigest()))
    print(f"{total:,} cases per public implementation")


if __name__ == "__main__":
    main()
