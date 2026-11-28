"""Build or verify the reviewed CC0 source ZIP. Python 3.9+, no dependencies."""
import argparse
import hashlib
import io
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
ZIP = "algorithms-cc0-source.zip"
CHECKSUM = ZIP + ".sha256"
COMMON = {"go", "java", "python", "ruby", "rust"}
PORTS = {
    "sorting/exact-slot-sort": COMMON | {"cpp", "csharp"},
    "sorting/one-spill-sort": COMMON | {"cpp"},
    "sorting/twin-bucket-sort": COMMON | {"cpp"},
    "sorting/any-spacing-pair-sort": COMMON | {"cpp"},
    "sorting/mean-width-pair-sort": COMMON | {"cpp", "swift", "javascript"},
    "intervals/phase-window-counter": COMMON,
    "intervals/anchor-mask-counter": COMMON,
    "intervals/cadence-fold-counter": COMMON | {"cpp"},
    "intervals/peak-pair-profile": COMMON | {"cpp"},
    "intervals/rank-raster-profile": (COMMON - {"go"}) | {"cpp"},
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fail(message):
    raise ValueError(message)


def clean_path(name):
    parts = name.split("/")
    if not all(re.fullmatch(r"[A-Za-z0-9_.-]+", s) and s not in {".", ".."} for s in parts):
        fail("nonportable or unsafe path: " + name)
    return PurePosixPath(name)


def read_regular(root, name):
    path = root
    for piece in clean_path(name).parts:
        path = path / piece
        if path.is_symlink():
            fail("symlink: " + str(path))
    if not path.is_file():
        fail("missing regular file: " + str(path))
    return path.read_bytes()


def contents():
    manifest = read_regular(HERE, "files.txt")
    result, seen = {}, {"source-files.txt", "sha256sums"}
    for number, line in enumerate(manifest.decode("utf-8").splitlines(), 1):
        if line.startswith("#"):
            continue
        fields = line.split("  ")
        if len(fields) not in (2, 3) or not re.fullmatch("[0-9a-f]{64}", fields[0]):
            fail(f"bad manifest row {number}")
        digest, dest = fields[:2]
        clean_path(dest)
        if dest.casefold() in seen:
            fail("duplicate or reserved archive path: " + dest)
        seen.add(dest.casefold())
        data = read_regular(ROOT, fields[-1])
        if sha(data) != digest:
            fail("bytes differ from reviewed manifest: " + fields[-1])
        result[dest] = data
    paths = set(result)
    guides = {name.rsplit("/", 1)[0] for name in result if name.endswith("/README.md") and name.count("/") == 3}
    if guides != {f"{leaf}/{lang}" for leaf, langs in PORTS.items() for lang in langs}:
        fail("incomplete or unexpected port inventory")
    for leaf, langs in PORTS.items():
        slug = leaf.split("/")[1]
        model = slug.title().replace("-", "")
        if f"{leaf}/{model}.lean" not in paths:
            fail("missing canonical Lean proof: " + leaf)
        for lang in sorted(langs):
            entries = {
                "cpp": ["sort.hpp" if leaf.startswith("sorting/") else slug.replace("-", "_") + ".hpp", "CMakeLists.txt"],
                "csharp": ["src/ExactSlotSort.cs", "src/Algorithms.Sorting.ExactSlotSort.csproj"],
                "go": ["go.mod", "sort.go" if leaf.startswith("sorting/") else ("counter.go" if slug.endswith("counter") else "profile.go")],
                "java": [model + ".java", "pom.xml"],
                "javascript": ["index.mjs", "number-lane-sort.mjs", "mean-width-pair-sort.mjs", "package.json"],
                "python": [slug.replace("-", "_") + ".py", "pyproject.toml"],
                "ruby": ["lib/" + slug.replace("-", "_") + ".rb", slug + ".gemspec"],
                "rust": ["src/lib.rs", "Cargo.toml"],
                "swift": ["Package.swift", "Sources/MeanWidthPairSort/MeanWidthPairSort.swift"],
            }[lang]
            for f in entries:
                if f"{leaf}/{lang}/{f}" not in paths:
                    fail(f"missing {leaf}/{lang}/{f}")
    if ("intervals/rank-raster-profile/RollingWindow.lean" not in paths or
            result.get("LICENSE") != read_regular(ROOT, "LICENSE") or "NOTICE.txt" not in result):
        fail("missing supplemental proof, license or notice")
    result["SOURCE-FILES.txt"] = manifest
    result["SHA256SUMS"] = "".join(f"{sha(result[k])}  {k}\n" for k in sorted(result)).encode("utf-8")
    return result


def encode(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as z:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            z.writestr(info, data)
    return buf.getvalue()


def verify(archive, checksum, files):
    data = read_regular(archive.parent, archive.name)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        infos = z.infolist()
        if [i.filename for i in infos] != sorted(files):
            fail("extra, missing, duplicate or out-of-order archive members")
        for i in infos:
            if not stat.S_ISREG(i.external_attr >> 16):
                fail("archive member is not a regular file: " + i.filename)
            if i.file_size != len(files[i.filename]) or z.read(i) != files[i.filename]:
                fail("archive payload differs: " + i.filename)
    if data != encode(files):
        fail("archive container differs from canonical deterministic encoding")
    expected = f"{sha(data)}  {archive.name}\n".encode("ascii")
    if read_regular(checksum.parent, checksum.name) != expected:
        fail("outer archive checksum differs")
    print(f"Verified {len(files)} members, 60 ports, nine languages and eleven Lean files. SHA-256 {sha(data)}")


def write_atomic(path, data):
    if path.is_symlink():
        fail("refusing to replace symlink: " + str(path))
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
        name = tmp.name
    try:
        os.chmod(name, 0o644)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build", action="store_true", help="rebuild both outputs from reviewed source")
    p.add_argument("--out", type=Path, default=HERE, help="directory holding the archive and its checksum")
    args = p.parse_args()
    out = args.out.absolute()
    files = contents()
    if args.build:
        out.mkdir(parents=True, exist_ok=True)
        data = encode(files)
        write_atomic(out / ZIP, data)
        write_atomic(out / CHECKSUM, f"{sha(data)}  {ZIP}\n".encode("ascii"))
    verify(out / ZIP, out / CHECKSUM, files)


if __name__ == "__main__":
    main()
