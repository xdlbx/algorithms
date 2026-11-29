"""Build from the sdist, then install and verify the wheel from a clean directory."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
import venv

HERE = Path(__file__).resolve().parent
PORT = HERE.parent
KERNEL_SHA256 = "42baf812956296c5267e854a9cb7a3bd9396236e5919f73ea08746ae2199b6f8"
ARCH = {"amd64": "X64", "x86_64": "X64", "arm64": "ARM64", "aarch64": "ARM64"}


def run(*args, cwd):
    subprocess.run(args, cwd=cwd, check=True)


def check(output, expected_arch, revision):
    observed_arch = ARCH.get(platform.machine().lower())
    if observed_arch != expected_arch:
        raise ValueError(f"expected native {expected_arch}, observed {platform.machine()}")
    if sha256((PORT / "native.cpp").read_bytes()).hexdigest() != KERNEL_SHA256:
        raise ValueError("package source differs from the timed native kernel")
    if output.exists():
        raise ValueError("use a new output directory")
    output.mkdir(parents=True)
    with TemporaryDirectory(prefix="cap-and-select-") as tmp:
        scratch = Path(tmp)
        source = scratch / "source"
        source.mkdir()
        for name in ("LICENSE", "README.md", "cap_and_select.py", "native.cpp",
                     "pyproject.toml", "python_module.cpp", "setup.py"):
            (source / name).write_bytes((PORT / name).read_bytes())
        run(sys.executable, "-m", "build", "--no-isolation", "--outdir", str(output), cwd=source)
        wheel, = output.glob("*.whl")
        sdist, = output.glob("*.tar.gz")
        env = scratch / "consumer"
        venv.EnvBuilder(with_pip=True).create(env)
        interpreter = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        run(str(interpreter), "-I", "-m", "pip", "install", "numpy==2.3.5", str(wheel), cwd=scratch)
        run(str(interpreter), "-I", str(HERE / "consumer.py"), cwd=scratch)
        run(str(interpreter), "-I", "-m", "pip", "check", cwd=scratch)
    receipt = {
        "revision": revision,
        "system": platform.system(),
        "arch": observed_arch,
        "python": platform.python_version(),
        "kernel_sha256": KERNEL_SHA256,
        "artifacts": {path.name: sha256(path.read_bytes()).hexdigest() for path in (wheel, sdist)},
        "consumer": "passed",
    }
    (output / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--arch", choices=("X64", "ARM64"), required=True)
    parser.add_argument("--revision", required=True)
    args = parser.parse_args()
    check(args.output.resolve(), args.arch, args.revision)
