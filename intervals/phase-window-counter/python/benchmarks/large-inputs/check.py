"""Replay six million-key analytic phase-count oracles in four languages."""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from array import array

HERE = Path(__file__).resolve().parent
ALGORITHM = HERE.parents[2]
sys.path.insert(0, str(ALGORITHM / 'python'))
from counter import count

MAX_WORD = 2**64 - 1
N = 2**20


def cases(n):
    width = 37
    # Keep the final keys at the unsigned endpoint while preserving the distances.
    origin = MAX_WORD - ((n // 2 - 1) * 4 * width + 43)
    yield 'nonwrapping-pairs', width, 1, 9, (4*width*(i//2) + (2, 11)[i%2] for i in range(n))
    yield 'translated-pairs-near-uint64-max', width, 1, 13, (
        origin + 4*width*(i//2) + (30, 43)[i%2] for i in range(n))
    yield 'minute-clock-in-seconds', 60, 1, 60, (1_600_000_000 + 60*i for i in range(n))
    yield 'duplicate-triplet-at-tail', 257, 2, 0, (257*min(i, n-3) for i in range(n))
    yield 'capacity-covers-all-full-width', MAX_WORD, n, MAX_WORD, (i for i in range(n))
    # The two short arcs (1, 4] and (10, 12] do not overlap.
    yield 'two-incompatible-windows', width, 1, 0, (
        (1, 4, 4*width+10, 4*width+12)[i] if i < 4 else (i+4)*width for i in range(n))


def run(args):
    subprocess.run(args, check=True)


def main(output):
    fields = ('family', 'n', 'width', 'capacity', 'expected', 'python', 'java', 'rust', 'ruby', 'input_sha256')
    with tempfile.TemporaryDirectory() as tmp, output.open('w', newline='') as dest:
        build = Path(tmp)
        java = os.getenv('JAVA', 'java')
        rustc = os.getenv('RUSTC', 'rustc')
        ruby = os.getenv('RUBY', 'ruby')
        run([os.getenv('JAVAC','javac'), '-d', build, ALGORITHM/'java/PhaseWindowCounter.java',
             ALGORITHM/'java/checks/LargePhaseCheck.java'])
        library = build/'libphase_window_counter.rlib'
        run([rustc, '--edition=2021', '-O', '--crate-name', 'phase_window_counter', '--crate-type=lib',
             ALGORITHM/'rust/src/lib.rs', '-o', library])
        run([rustc, '--edition=2021', '-O', ALGORITHM/'rust/checks/large_phase.rs',
             '--extern', f'phase_window_counter={library}', '-o', build/'phase-check'])
        reader_commands = {'java': [java, '-cp', build, 'LargePhaseCheck'],
                           'rust': [build/'phase-check'], 'ruby': [ruby, ALGORITHM/'ruby/checks/large_phase.rb']}
        writer = csv.DictWriter(dest, fields, lineterminator='\n')
        writer.writeheader()
        for family, width, capacity, expected, values in cases(N):
            keys = array('Q', values)
            assert len(keys) == N and keys.itemsize == 8
            assert all(keys[i-1] <= keys[i] for i in range(1,N))
            results = {'python': count(keys.tolist(), width, capacity)}
            if sys.byteorder != 'little':
                keys.byteswap()
            raw = keys.tobytes()
            fixture = build/'fixture.u64le'
            fixture.write_bytes(raw)
            for lang, cmd in reader_commands.items():
                answer = subprocess.check_output([*cmd,fixture,str(width),str(capacity)], text=True)
                results[lang] = int(answer.strip())
            if any(answer != expected for answer in results.values()):
                raise AssertionError((family, expected, results))
            writer.writerow(dict(family=family,n=N,width=width,capacity=capacity,expected=expected,
                                 input_sha256=hashlib.sha256(raw).hexdigest(),**results))
    print('Verified six 1,048,576-key oracles in all four languages.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=HERE/'checks.csv')
    main(parser.parse_args().output)
