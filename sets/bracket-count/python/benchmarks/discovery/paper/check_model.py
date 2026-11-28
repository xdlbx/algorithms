"""Replay Lean, the archived native kernel and a Python-set oracle on generated inputs.

Requires Python 3.9+, Lean 4.36.0 via elan and an ARM64 or SSE2 C++20 compiler
on macOS or Linux. All generated tools and the deliberate mutant live in a
temporary directory. No dataset download or timing is involved.
"""

import ctypes
from itertools import combinations, product
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile


DISCOVERY = Path(__file__).resolve().parent.parent
MODEL = DISCOVERY.parents[2] / "BracketCount.lean"
NATIVE = DISCOVERY / "counts.cpp"
ROUTES = ["empty", "disjoint", "clippedEmpty", "denseLeft", "denseRight", "fallback"]
U32_MAX = 2**32 - 1

RUNNER = """
private def parseKeys (s : String) : Except String (List Nat) :=
  if s.isEmpty then pure []
  else (s.splitOn ",").mapM fun key =>
    key.toNat?.elim (throw ("invalid key: " ++ key)) pure

def main (args : List String) : IO Unit := do
  let [input, output] := args | throw (IO.userError "expected input and output files")
  let lines ← IO.FS.readFile input
  let stream ← IO.FS.Handle.mk output .write
  for line in lines.splitOn "\\n" do
    unless line.isEmpty do
      let [left, right] := line.splitOn "\\t" | throw (IO.userError "expected two lists")
      let xs ← IO.ofExcept (parseKeys left)
      let ys ← IO.ofExcept (parseKeys right)
      let (route, count) := BracketCount.bracketModel xs ys
      stream.putStrLn (toString (repr route) ++ "\\t" ++ toString count)
"""


def cases():
    # Shift an exhaustive six-key alphabet up to the uint32 maximum as well.
    for base in (0, U32_MAX - 5):
        words = tuple(range(base, base + 6))
        subsets = [s for n in range(7) for s in combinations(words, n)]
        yield from product(subsets, repeat=2)
    for n in (15, 16, 17):
        # A two-key shorter list crosses the integer 8:1 threshold at n=16.
        small = (0, 100)
        large = (*range(n - 1), 100)
        yield small, large
        yield large, small
    yield (0, U32_MAX), (0, U32_MAX)
    yield (0, 4294967294, U32_MAX), (0, U32_MAX)
    yield (2, 4), (0, 4, 6)


def compile_kernel(source, output):
    compiler = shlex.split(os.environ.get("CXX", "c++"))
    shared = "-dynamiclib" if sys.platform == "darwin" else "-shared"
    subprocess.run([*compiler, "-std=c++20", "-O2", "-fPIC", shared, str(source), "-o", str(output)], check=True)
    lib = ctypes.CDLL(str(output))
    ptr = ctypes.POINTER(ctypes.c_uint32)
    inputs = [ptr, ctypes.c_size_t, ptr, ctypes.c_size_t]
    lib.bracket_route.argtypes = inputs
    lib.bracket_route.restype = ctypes.c_uint
    lib.count_u32.argtypes = [ctypes.c_uint, *inputs]
    lib.count_u32.restype = ctypes.c_uint64
    return lib


def native(lib, left, right):
    a = (ctypes.c_uint32 * len(left))(*left)
    b = (ctypes.c_uint32 * len(right))(*right)
    args = (a, len(a), b, len(b))
    return ROUTES[lib.bracket_route(*args)], lib.count_u32(0, *args)


def check():
    inputs = list(cases())
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        runner = tmp / "Runner.lean"
        runner.write_text(MODEL.read_text(encoding="utf-8") + RUNNER, encoding="utf-8")
        fixtures = tmp / "inputs.tsv"
        fixtures.write_text("".join(",".join(map(str, a)) + "\t" + ",".join(map(str, b)) + "\n"
                                    for a, b in inputs), encoding="ascii")
        output = tmp / "answers.tsv"
        subprocess.run(["lean", "+leanprover/lean4:v4.36.0", "-DwarningAsError=true", "--run",
                        str(runner), str(fixtures), str(output)], check=True)
        answers = output.read_text(encoding="ascii").splitlines()
        if len(answers) != len(inputs):
            raise ValueError("incomplete Lean output")
        lib = compile_kernel(NATIVE, tmp / "kernel.so")
        route_counts = dict.fromkeys(ROUTES, 0)
        for i, ((a, b), answer) in enumerate(zip(inputs, answers)):
            route, number = answer.split("\t")
            modeled = route.rsplit(".", 1)[-1], int(number)
            actual = native(lib, a, b)
            expected = len(set(a).intersection(b))
            if actual != modeled or actual[1] != expected:
                raise ValueError(f"case {i}: native {actual}, Lean {modeled}, oracle {expected}")
            route_counts[actual[0]] += 1
        if not all(route_counts.values()):
            raise ValueError("incomplete route coverage")

        source = NATIVE.read_text(encoding="utf-8")
        old = "std::upper_bound(first,last,hi)"
        if source.count(old) != 1:
            raise ValueError("check the mutation target against the archived source")
        mutant_path = tmp / "mutant.cpp"
        mutant_path.write_text(source.replace(old, "std::lower_bound(first,last,hi)"), encoding="utf-8")
        mutant = compile_kernel(mutant_path, tmp / "mutant.so")
        a, b = (2, 4), (0, 4, 6)
        if native(lib, a, b)[1] != 1 or native(mutant, a, b)[1] != 0:
            raise ValueError("expected upper-bound mutation to omit the shared right endpoint")
        print(json.dumps({"matched": len(inputs), "routes": route_counts,
                          "mutated_upper_bound": {"expected": 1, "observed": 0}}, indent=2))


if __name__ == "__main__":
    check()
