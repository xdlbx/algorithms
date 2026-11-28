"""Build the documented CMake and Cargo consumers in fresh directories using public GitHub sources.

Run from any directory in a Git checkout retaining the two original Rank Raster release tags:
    python3 source-cpp-rust.py --output source-cpp-rust.csv
Requires CMake >= 3.28, a C++20 toolchain, Cargo, Git, and network access.
"""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[5]
REV = "7d0fbc028d0c8607f3c45bdff8980532f45ac1fb"
RUST_ROOT = "f7642b0ed4aa77bf6adc20df90fbb4bb1fc5e6df"
TAG_REV = "8aef98de9e5f396d6568c4cc1c8ae87d23045a05"
GIT = "https://github.com/xdlbx/algorithms.git"
FIELDS = "algorithm language transport ref source_revision source_directory verified_files verified_source_sha256 consumer_status".split()


def demand(condition, message):
    if not condition:
        raise ValueError(message)


def run(args, cwd, env=None):
    p = subprocess.run(args, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode:
        raise RuntimeError(f"{' '.join(map(str, args))} failed in {cwd}\n{p.stdout.decode(errors='replace')}")
    return p.stdout


def git(*args):
    return run(["git", *args], ROOT)


def fence(text, language):
    matches = re.findall(rf"^```{language}\n(.*?)\n```$", text, re.M | re.S)
    demand(len(matches) == 1, f"Expected one {language} example")
    return matches[0] + "\n"


def code(leaf, language):
    source = (leaf / "README.md").read_text().split("\n## Source usage\n", 1)[1].split("\n## ", 1)[0]
    direct, remote = source.split("\n### Install from GitHub\n")
    return fence(direct, language), fence(remote, "toml" if language == "rust" else "cmake")


def verify_files(actual, relative, ref, filenames):
    verified = hashlib.sha256()
    for file in sorted(filenames):
        expected = git("show", f"{ref}:{relative}/{file}")
        data = (actual / file).read_bytes()
        demand(data == expected, f"{actual / file} differs from {ref}:{relative}/{file}")
        verified.update(f"{file}\t{hashlib.sha256(data).hexdigest()}\n".encode())
    return len(filenames), verified.hexdigest()


def verify(leaf, scratch, cargo_home):
    lang, slug = leaf.name, leaf.parent.name
    relative = leaf.relative_to(ROOT).as_posix()
    tag = f"rank-raster-profile-{lang}-v0.1.0"
    released = slug == "rank-raster-profile"
    original = TAG_REV if released else REV
    if released:
        demand(git("rev-parse", f"{tag}^{{commit}}").decode().strip() == TAG_REV, tag)
    app, dependency = code(leaf, lang)
    if lang == "cpp":
        ref = tag if released else REV
        demand(f"SOURCE_SUBDIR {relative}\n" in dependency and ref in dependency, f"Wrong remote CMake pin in {leaf}")
        (scratch / "CMakeLists.txt").write_text(dependency)
        (scratch / "app.cpp").write_text(app)
        build = scratch / "build"
        run(["cmake", "-S", ".", "-B", str(build), "-DCMAKE_BUILD_TYPE=Release"], scratch)
        run(["cmake", "--build", str(build), "--config", "Release", "--target", "app"], scratch)
        apps = [p for p in (build / "app", build / "app.exe", build / "Release/app.exe", build / "Release/app") if p.is_file()]
        demand(len(apps) == 1, f"Expected one consumer executable under {build}")
        run([str(apps[0])], scratch)
        source = build / "_deps" / f"{slug.replace('-', '_')}_source-src" / relative
        files = ["CMakeLists.txt", *(p.name for p in source.glob("*.hpp"))]
        demand(len(files) >= 2, f"No headers in {source}")
        selected = relative
        transport = "CMake FetchContent HTTPS"
    else:
        ref = RUST_ROOT if released else REV
        demand(f'git = "{GIT}"' in dependency and f'rev = "{ref}"' in dependency, f"Wrong remote Cargo pin in {leaf}")
        (scratch / "src").mkdir()
        (scratch / "src/main.rs").write_text(app)
        (scratch / "Cargo.toml").write_text('[package]\nname = "verify-consumer"\nversion = "0.0.0"\nedition = "2021"\n' + dependency)
        env = {**os.environ, "CARGO_HOME": str(cargo_home)}
        metadata = json.loads(run(["cargo", "metadata", "--format-version", "1", "--quiet"], scratch, env))
        matches = [p for p in metadata["packages"] if p["name"] == slug]
        demand(len(matches) == 1 and matches[0]["source"].endswith("#" + ref), f"Wrong Cargo resolution for {slug}")
        source = Path(matches[0]["manifest_path"]).parent
        checkout = Path(run(["git", "rev-parse", "--show-toplevel"], source).decode().strip())
        selected = source.relative_to(checkout).as_posix()
        demand(selected == ("." if released else relative), f"Cargo resolved {selected} for {slug}")
        if released:
            actual_tree = run(["git", "rev-parse", "HEAD^{tree}"], checkout).strip()
            demand(actual_tree == git("rev-parse", f"{tag}:{relative}").strip(), "Root differs from original tagged directory")
            demand(not matches[0]["dependencies"], "Released Cargo package acquired a dependency")
        run(["cargo", "run", "--locked", "--offline", "--quiet"], scratch, env)
        files = ["Cargo.toml", *(p.relative_to(source).as_posix() for p in (source / "src").rglob("*.rs"))]
        demand(len(files) >= 2, f"No Rust sources in {source}")
        transport = "Cargo Git"
    n, digest = verify_files(source, relative, original, files)
    return dict(zip(FIELDS, (slug, lang, transport, ref, original, selected, n, digest, "passed")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--work", type=Path, help="Temporary build parent (writeable, with free disk space)")
    parser.add_argument("--language", choices=["cpp", "rust"], help="Check just one ecosystem")
    args = parser.parse_args()
    langs = [args.language] if args.language else ["cpp", "rust"]
    result = []
    with tempfile.TemporaryDirectory(dir=args.work) as batch:
        cargo_home = Path(batch) / "cargo-home"
        for lang in langs:
            leaves = sorted(ROOT.glob(f"*/*/{lang}/README.md"))
            demand(len(leaves) == (8 if lang == "cpp" else 10), f"Unexpected {lang} inventory")
            for guide in leaves:
                with tempfile.TemporaryDirectory(dir=batch) as tmp:
                    row = verify(guide.parent, Path(tmp), cargo_home)
                result.append(row)
                print(f"passed {lang} {row['algorithm']}", flush=True)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(result)
    args.output.write_text(buf.getvalue())


if __name__ == "__main__":
    main()
