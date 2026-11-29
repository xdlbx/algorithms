"""Build one independently versioned offline ZIP for each selected qualified language."""
import argparse
from email.parser import BytesParser
import gzip
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import tomllib
from xml.etree import ElementTree
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from verify_release import NS, eligible, git, identity, local_ports, manifest, module_path, options, ports


def digest(data):
    return sha256(data).hexdigest()


def run(args, cwd=None, env=None):
    proc = subprocess.run(list(map(str, args)), cwd=cwd, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True)
    if proc.returncode:
        raise RuntimeError(f"{args[0]} failed ({proc.returncode}):\n{proc.stdout[-4000:]}")


def cpp_header(leaf):
    return "sort.hpp" if leaf.parent.name == "sorting" else leaf.name.replace("-", "_") + ".hpp"


def native_python(port):
    if port.language != "python":
        return False
    project = tomllib.loads(manifest(port.leaf, "python").read_text())
    return project.get("tool", {}).get("algorithms", {}).get("distribution") == "native-sdist"


def sources(port):
    leaf, lang = port.leaf, port.language
    folder = leaf / lang
    paths = [manifest(leaf, lang)]
    if lang == "python":
        project = tomllib.loads(paths[0].read_text())
        paths += [folder / (name.replace(".", "/") + ".py")
                  for name in project["tool"]["setuptools"]["py-modules"]]
        paths += [folder / project["project"]["readme"]]
        if native_python(port):
            paths += [folder / name for name in ("LICENSE", "setup.py", "native.cpp", "python_module.cpp")]
    elif lang == "go":
        paths += [folder / "go.mod", *folder.glob("*.go")]
        for name in ("go.sum", "README.md", "LICENSE", "LICENSE.txt"):
            if (folder / name).is_file():
                paths.append(folder / name)
        if not any(p.suffix == ".go" and not p.name.endswith("_test.go") for p in paths):
            raise ValueError(f"missing public Go package in {folder}")
    elif lang == "ruby":
        paths += list((folder / "lib").rglob("*.rb")) + [folder / "README.md"]
    elif lang == "rust":
        paths += [folder / "README.md", folder / "Cargo.lock"]
        paths += [p for p in (folder / "src").rglob("*") if p.is_file()]
        paths += [p for p in (folder / "tests").rglob("*") if p.is_file()]
        if (folder / "build.rs").is_file():
            paths.append(folder / "build.rs")
    elif lang == "java":
        compiler = ElementTree.parse(paths[0]).find(f".//{NS}plugin[{NS}artifactId='maven-compiler-plugin']")
        includes = [] if compiler is None else compiler.findall(f"{NS}configuration/{NS}includes/{NS}include")
        patterns = [item.text for item in includes] or ["*.java"]
        java = {p for pat in patterns for p in folder.glob(pat) if p.is_file()}
        if not java:
            raise ValueError(f"no Java sources match the POM in {folder}")
        paths += list(java)
    else:
        paths += [folder / "README.md", *folder.glob("*.hpp")]
        if (folder / "test.cpp").is_file():
            paths.append(folder / "test.cpp")
        if folder / cpp_header(leaf) not in paths:
            raise ValueError(f"missing C++ interface in {folder}")
    if lang == "rust" and (folder / "LICENSE").is_file():
        paths.append(folder / "LICENSE")
    files = checked_files(folder, paths)
    if native_python(port) and files["LICENSE"] != repository_license(port):
        raise ValueError("native Python license differs from the repository license")
    if lang in ("cpp", "go"):
        # A header-only extraction and our plain Go ZIP must carry their own legal text.
        # The Go module proxy independently applies the repository-root LICENSE rule.
        files.setdefault("LICENSE", repository_license(port))
    return files


def checked_files(root, paths):
    result = {}
    for path in sorted(set(paths)):
        if path.resolve() != path or not path.is_file() or not path.is_relative_to(root):
            raise ValueError(f"expected a regular source within {root}: {path}")
        result[path.relative_to(root).as_posix()] = path.read_bytes()
    return result


def repository_license(port):
    root = port.leaf.parent.parent
    return checked_files(root, [root / "LICENSE"])["LICENSE"]


def docs(port):
    pdf, = port.leaf.glob("*.pdf")
    lean, = port.leaf.glob("*.lean")
    return {**checked_files(port.leaf, [pdf, lean]), "LICENSE": repository_license(port)}


def abi_sources(port):
    if port.leaf.name != "mean-width-pair-sort" or port.language not in ("python", "ruby"):
        return {}
    folder = port.leaf / "cpp"
    test = "test_python.py" if port.language == "python" else "test_ruby.rb"
    names = ["grid.hpp", "pairs.hpp", "sort.hpp",
             *["native/" + x for x in ("CMakeLists.txt", "mean_width_pair_sort.cpp",
                                       "mean_width_pair_sort.h", "test_abi.c", test)]]
    return {"cpp/" + name: data for name, data in checked_files(folder, [folder / x for x in names]).items()}


def check_tagged_inputs(port, root, inputs, extra):
    if not port.commit:
        return
    files = {f"{port.language}/{name}": data for name, data in inputs.items()}
    files.update(extra)
    for rel, data in files.items():
        path = port.leaf / rel
        if rel == "LICENSE" or (rel == f"{port.language}/LICENSE" and not path.is_file()):
            path = root / "LICENSE"
        relative = path.relative_to(root).as_posix()
        if git(root, "show", f"{port.commit}:{relative}").stdout != data:
            raise ValueError(f"{path} differs from {port.tag}")


def package_name(port):
    slug = port.leaf.name
    version = port.version
    if port.language == "python":
        if native_python(port):
            return f"{slug.replace('-', '_')}-{version}.tar.gz"
        return f"{slug.replace('-', '_')}-{version}-py3-none-any.whl"
    ext = {"java": "jar", "ruby": "gem", "rust": "crate", "cpp": "zip", "go": "zip"}[port.language]
    suffix = {"cpp": "-headers", "go": "-go-source"}.get(port.language, "")
    return f"{slug}-{version}{suffix}.{ext}"


def zipped(files):
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name, data in sorted(files.items()):
            entry = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.compress_type = ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compresslevel=9)
    return buffer.getvalue()


def zip_members(data):
    with ZipFile(BytesIO(data)) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or archive.testzip():
            raise ValueError("duplicate ZIP member or corrupt content")
        return {name: archive.read(name) for name in names if not name.endswith("/")}


def tar_members(data):
    with tarfile.open(fileobj=BytesIO(data), mode="r:*") as archive:
        files = {}
        for entry in archive:
            if entry.isdir():
                continue
            if not entry.isfile() or entry.name in files or Path(entry.name).is_absolute() or ".." in Path(entry.name).parts:
                raise ValueError(f"invalid package member {entry.name}")
            files[entry.name] = archive.extractfile(entry).read()
        return files


def cpp_package_files(inputs):
    return {("include/" + name if name.endswith(".hpp") else name): data for name, data in inputs.items()}


def build_package(port, inputs):
    lang, slug = port.language, port.leaf.name
    if lang == "cpp":
        return zipped(cpp_package_files(inputs))
    if lang == "go":
        return zipped(inputs)
    with TemporaryDirectory() as td:
        work = Path(td)
        stage = work / "project"
        out = work / "out"
        out.mkdir()
        for name, data in inputs.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        env = dict(os.environ, SOURCE_DATE_EPOCH="315619200")
        product = out / package_name(port)
        if native_python(port):
            run([sys.executable, "-m", "build", "--sdist", "--no-isolation", "--outdir", out, stage], env=env)
        elif lang == "python":
            run([sys.executable, "-m", "pip", "wheel", "--disable-pip-version-check", "--no-index", "--no-deps",
                 "--no-build-isolation", "--wheel-dir", out, stage], env=env)
        elif lang == "ruby":
            run([env.get("GEM", "gem"), "build", slug + ".gemspec", "--output", product], stage, env)
        elif lang == "rust":
            target = work / "target"
            run([env.get("CARGO", "cargo"), "package", "--allow-dirty", "--offline", "--locked",
                 "--target-dir", target], stage, env)
            shutil.copyfile(target / "package" / product.name, product)
        else:
            classes = work / "classes"
            classes.mkdir()
            run([env.get("JAVAC", "javac"), "--release", "17", "-d", classes,
                 *[stage / name for name in inputs if name.endswith(".java")]], env=env)
            files = {p.relative_to(classes).as_posix(): p.read_bytes() for p in classes.rglob("*.class")}
            prefix = f"META-INF/maven/research.algorithms/{slug}/"
            files[prefix + "pom.xml"] = inputs["pom.xml"]
            files[prefix + "pom.properties"] = (f"groupId=research.algorithms\nartifactId={slug}\nversion={port.version}\n").encode()
            product.write_bytes(zipped(files))
        if [p.name for p in out.iterdir()] != [product.name]:
            raise ValueError(f"expected a single {product.name}")
        return product.read_bytes()


def verify_package(port, package, inputs):
    """Check the actual payload and version metadata, even when a build cache is reused."""
    lang, slug = port.language, port.leaf.name
    if native_python(port):
        stem = package_name(port).removesuffix(".tar.gz")
        members = tar_members(package)
        prefix = stem + "/"
        if any(not name.startswith(prefix) for name in members):
            raise ValueError("unexpected native Python sdist root")
        files = {name.removeprefix(prefix): value for name, value in members.items()}
        metadata = BytesParser().parsebytes(files["PKG-INFO"])
        allowed = {"PKG-INFO", "setup.cfg"}
        allowed.update(f"{slug.replace('-', '_')}.egg-info/{name}" for name in (
            "PKG-INFO", "SOURCES.txt", "dependency_links.txt", "requires.txt", "top_level.txt"))
        if (metadata["Name"] != slug or metadata["Version"] != port.version
                or metadata.get_all("License-Expression") != ["CC0-1.0"]
                or files.get("setup.cfg", b"").replace(b"\r\n", b"\n") != b"[egg_info]\ntag_build = \ntag_date = 0\n\n"
                or {name: data for name, data in files.items() if name not in allowed} != inputs):
            raise ValueError("native Python sdist source or metadata differs from the release")
        return
    if lang in ("cpp", "go", "java", "python"):
        members = zip_members(package)
    else:
        members = tar_members(package)
    if lang == "cpp":
        if members != cpp_package_files(inputs):
            raise ValueError("C++ header package differs from source")
    elif lang == "go":
        if members != inputs:
            raise ValueError("Go source ZIP differs from its release sources")
    elif lang == "java":
        prefix = f"META-INF/maven/research.algorithms/{slug}/"
        expected = {prefix + name for name in ("pom.xml", "pom.properties")}
        roots = {p[:-5] for p in inputs if p.endswith(".java")}
        package_path = "research/algorithms/" + port.leaf.parent.name + "/"
        if (members.get(prefix + "pom.xml") != inputs["pom.xml"]
                or members.get(prefix + "pom.properties") !=
                    f"groupId=research.algorithms\nartifactId={slug}\nversion={port.version}\n".encode()
                or not {package_path + c + ".class" for c in roots} <= members.keys()
                or any(not (k.startswith(package_path) and k.endswith(".class")
                            and k[len(package_path):-6].split("$")[0] in roots and v.startswith(b"\xca\xfe\xba\xbe"))
                       for k, v in members.items() if k not in expected)):
            raise ValueError("JAR classes or Maven identity mismatch")
    elif lang == "python":
        meta, = [k for k in members if k.endswith(".dist-info/METADATA")]
        values = BytesParser().parsebytes(members[meta])
        declared = tomllib.loads(inputs["pyproject.toml"].decode())["project"].get("license")
        if isinstance(declared, str) and values.get_all("License-Expression") != [declared]:
            raise ValueError("wheel license expression differs from its project")
        modules = {k: v for k, v in inputs.items() if k.endswith(".py")}
        dist_info = meta.rsplit("/", 1)[0] + "/"
        if (values["Name"] != slug or values["Version"] != port.version or
                {k: v for k, v in members.items() if not k.startswith(dist_info)} != modules):
            raise ValueError("wheel module contents or identity mismatch")
    elif lang == "ruby":
        metadata = gzip.decompress(members["metadata.gz"]).decode()
        if not re.search(r"^name: " + re.escape(slug) + "$", metadata, re.M) or not re.search(
                r"^version: !ruby/object:Gem::Version\n  version: " + re.escape(port.version) + "$", metadata, re.M):
            raise ValueError("gem identity mismatch")
        declaration = re.search(r"""^  spec\.license = ['"]([^'"]+)['"]$""",
                                inputs[slug + ".gemspec"].decode(), re.M)
        if declaration:
            block = re.search(r"^licenses:\n((?:- [^\n]+\n)+)", metadata, re.M)
            licenses = [] if block is None else [line[2:] for line in block[1].splitlines()]
            if licenses != [declaration[1]]:
                raise ValueError("gem license differs from its specification")
        payload = {k: v for k, v in inputs.items() if not k.endswith(".gemspec")}
        if tar_members(members["data.tar.gz"]) != payload:
            raise ValueError("gem payload differs from source")
    else:
        prefix = f"{slug}-{port.version}/"
        if any(not k.startswith(prefix) for k in members):
            raise ValueError("crate has an unexpected entry")
        inner = {k[len(prefix):]: v for k, v in members.items()}
        normalized = inner.pop("Cargo.toml")
        declared = tomllib.loads(inputs["Cargo.toml"].decode())["package"].get("license")
        if tomllib.loads(normalized.decode())["package"].get("license") != declared:
            raise ValueError("crate license expression differs from its manifest")
        if identity(port.leaf, lang, normalized.decode()) != port.version:
            raise ValueError("crate identity mismatch")
        inner["Cargo.toml"] = inner.pop("Cargo.toml.orig")
        if inner != inputs:
            raise ValueError("crate payload differs from source")


def cached_package(port, inputs, cache, rebuild):
    cache = cache / port.asset_stem
    cache.mkdir(parents=True, exist_ok=True)
    product = cache / package_name(port)
    record = cache / "build.json"
    source_hashes = {k: digest(v) for k, v in inputs.items()}
    if not rebuild and record.is_file() and product.is_file():
        data = product.read_bytes()
        saved = json.loads(record.read_text())
        if saved != {"sources": source_hashes, "product": digest(data), "tag": port.tag}:
            raise ValueError(f"cache differs for {port.tag}, run with --rebuild")
        verify_package(port, data, inputs)
        return data
    data = build_package(port, inputs)
    verify_package(port, data, inputs)
    product.write_bytes(data)
    record.write_text(json.dumps({"sources": source_hashes, "product": digest(data), "tag": port.tag},
                                 indent=2, sort_keys=True) + "\n")
    return data


def readme(port):
    lang, slug, name = port.language, port.leaf.name, package_name(port)
    module = slug.replace("-", "_")
    cls = "".join(part.title() for part in slug.split("-"))
    commands = {
        "cpp": f"Unzip `packages/{name}` and add its `include/` directory to your C++20 include path. Include `{cpp_header(port.leaf)}`. The header package contains its API guide.",
        "java": f"Run `jshell --class-path packages/{name}` on JDK 17+ and import `research.algorithms.{port.leaf.parent.name}.{cls}`.",
        "python": f"Run `python -m pip install --no-index --no-deps packages/{name}`, then `import {module}`.",
        "ruby": f"Run `gem install --local --no-document packages/{name}`, then `require '{module}'`.",
        "rust": f"Extract `packages/{name}` with `tar -xzf` and add `{slug} = {{ path = \"../{slug}-{port.version}\" }}` under your consumer's Cargo `[dependencies]`. Adjust the relative path to the extracted directory."
    }
    if native_python(port):
        commands["python"] = (f"With CPython 3.12 and a C++17 compiler, run "
                              f"`python -m pip install packages/{name}`. Import `select_native` from `{module}`.")
    if lang == "cpp" and (port.leaf / lang / "test.cpp").is_file():
        commands[lang] += " From the extracted header package, run `c++ -std=c++20 -O2 -I include test.cpp -o package-test && ./package-test`."
    if lang == "rust":
        commands[lang] += " From the extracted crate, run `cargo test --offline --release` for the packaged test suite."
    if lang == "go":
        path = module_path(port.leaf, port.version)
        commands["go"] = (f"From a consumer with its own go.mod, a tagged private-checkout install is "
                          f"`GOPRIVATE=github.com/xdlbx/algorithms go get {path}@v{port.version}`. "
                          f"For offline use, unzip `packages/{name}` into `../{slug}-go`, run "
                          f"`go mod edit -require={path}@v{port.version} -replace={path}@v{port.version}=../{slug}-go` "
                          f"and import `{path}`. Run the extracted module's tests with `go test ./...` from its root.")
    extra = ""
    if abi_sources(port):
        example = ("mean_width_pair_sort_native.NativeMeanWidthPairSort.load(path)" if lang == "python" else
                   "MeanWidthPairSort::Native.load(path) after require 'mean_width_pair_sort/native' (requires Fiddle)")
        extra = f"""

## Optional native library

This {lang} package includes an opt-in ABI 1 loader. Build the accompanying portable C++ source locally using CMake 3.16+ and C/C++ compilers.

```sh
cmake -S cpp/native -B native-build -DCMAKE_BUILD_TYPE=Release
cmake --build native-build --config Release
(cd native-build && ctest -C Release --output-on-failure)
```

Pass the resulting shared library path to `{example}`. The default package path uses the language implementation. The research paper identifies the implementations used for each timing.
"""
    commit = port.commit or "pre-tag build"
    proof, = port.leaf.glob("*.lean")
    return f"""# {slug} · {lang} {port.version}

Source tag `{port.tag}`. Source revision `{commit}`.

The repository’s original code, proof and paper in this bundle are dedicated under CC0 1.0 Universal (SPDX `CC0-1.0`). The full legal text is in `LICENSE`. Third-party materials retain their respective terms.

From the extracted directory, run `sha256sum -c SHA256SUMS` on Linux or `shasum -a 256 -c SHA256SUMS` on macOS.

{commands[lang]}

The accompanying paper reports the benchmark conditions, comparators and limitations. To check the accompanying proof with Lean 4.36.0, run `lean -DwarningAsError=true {proof.name}`.
{extra}""".encode()


def members_for(port, package, extra):
    files = {**extra, "packages/" + package_name(port): package, "README.md": readme(port)}
    files["SHA256SUMS"] = "".join(f"{digest(v)}  {k}\n" for k, v in sorted(files.items())).encode()
    return files


def verify_archive(path, port, root, recompile_java=False):
    if port.language not in eligible(port.leaf):
        raise ValueError(f"ineligible release: {port.tag}")
    if path.name != port.asset_stem + ".zip":
        raise ValueError(f"wrong asset filename for {port.tag}")
    inputs = sources(port)
    extra = {**docs(port), **abi_sources(port)}
    check_tagged_inputs(port, root, inputs, extra)
    with ZipFile(path) as archive:
        if any(entry.is_dir() for entry in archive.infolist()):
            raise ValueError(f"unexpected ZIP directory entry in {path.name}")
    files = zip_members(path.read_bytes())
    package = files["packages/" + package_name(port)]
    verify_package(port, package, inputs)
    if recompile_java and port.language == "java" and package != build_package(port, inputs):
        raise ValueError(f"JAR differs from a fresh compilation using the configured javac: {path.name}")
    if files != members_for(port, package, extra):
        raise ValueError(f"unexpected, missing, or altered files/checksums in {path.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options(parser)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--packages", type=Path, help="local package cache; default beside output")
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()
    chosen = ports(args)
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    cache = (args.packages or out.parent / "release-language-packages").resolve()
    flags = ["--output", out, "--packages", cache]
    if args.rebuild:
        flags.append("--rebuild")
    for port in local_ports(chosen, args, "build_bundles.py", flags):
        inputs = sources(port)
        extra = {**docs(port), **abi_sources(port)}
        check_tagged_inputs(port, args.root.resolve(), inputs, extra)
        package = cached_package(port, inputs, cache, args.rebuild)
        payload = zipped(members_for(port, package, extra))
        with TemporaryDirectory(dir=out) as temp:
            staged = Path(temp) / (port.asset_stem + ".zip")
            staged.write_bytes(payload)
            verify_archive(staged, port, args.root.resolve())
            staged.replace(out / staged.name)
        print(f"{port.asset_stem}.zip  {digest(payload)}", flush=True)
    print(f"{len(chosen)} qualified language releases")


if __name__ == "__main__":
    main()
