"""Build or reuse checked native packages and make deterministic offline release ZIPs."""
import argparse
from email.parser import BytesParser
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from xml.etree import ElementTree

from verify_release import ROOT, algorithms, verify
import tomllib


def digest(data):
    return sha256(data).hexdigest()


def run(args,cwd=None):
    proc=subprocess.run(list(map(str,args)),cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    if proc.returncode:raise RuntimeError(f"{args[0]} failed\n{proc.stdout[-4000:]}")


def inputs(leaf):
    py=tomllib.loads((leaf/"python/pyproject.toml").read_text())
    files={"python/README.md","python/pyproject.toml","ruby/README.md",f"ruby/{leaf.name}.gemspec",
           "rust/Cargo.toml","rust/README.md","java/pom.xml"}
    files.update("python/"+name.replace(".","/")+".py" for name in py["tool"]["setuptools"]["py-modules"])
    if (leaf/"rust/Cargo.lock").is_file():files.add("rust/Cargo.lock")
    for pattern in ("ruby/lib/**/*","rust/src/**/*","java/*.java"):
        files.update(str(p.relative_to(leaf)) for p in leaf.glob(pattern) if p.is_file())
    # Additional Java resource/source roots and build-script files become explicit inputs.
    for name in ("rust/build.rs",):
        if (leaf/name).is_file():files.add(name)
    return {name:digest((leaf/name).read_bytes()) for name in sorted(files)}


def java_sources(java_directory):
    """Compile the files selected by this package's Maven compiler configuration."""
    ns = {"m": "http://maven.apache.org/POM/4.0.0"}
    project = ElementTree.parse(java_directory/"pom.xml")
    compiler = project.find(".//m:plugin[m:artifactId='maven-compiler-plugin']", ns)
    included = compiler.findall("m:configuration/m:includes/m:include", ns) if compiler is not None else []
    patterns = [item.text for item in included] or ["*.java"]
    sources = sorted({path for pattern in patterns for path in java_directory.glob(pattern) if path.is_file()})
    if not sources:
        raise ValueError(f"no Java package sources matched {patterns}")
    return sources


def build_native(leaf,version,cache):
    cache.mkdir(parents=True,exist_ok=True)
    slug=leaf.name
    sources=inputs(leaf)
    with TemporaryDirectory() as tmp:
        work=Path(tmp)
        for name in sources:
            p=work/name
            p.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(leaf/name,p)
        out=work/"products";out.mkdir()
        run([sys.executable,"-m","pip","wheel","--disable-pip-version-check","--no-index","--no-deps",
             "--no-build-isolation","--wheel-dir",out,work/"python"])
        run([os.environ.get("GEM","gem"),"build",f"{slug}.gemspec","--output",out/f"{slug}-{version}.gem"],work/"ruby")
        run([os.environ.get("CARGO","cargo"),"package","--allow-dirty","--offline","--locked",
             "--manifest-path",work/"rust/Cargo.toml","--target-dir",work/"target"])
        shutil.copyfile(work/"target/package"/f"{slug}-{version}.crate",out/f"{slug}-{version}.crate")
        classes=work/"classes";classes.mkdir()
        run([os.environ.get("JAVAC","javac"),"--release","17","-d",classes,*java_sources(work/"java")])
        meta=classes/"META-INF/maven/research.algorithms"/slug;meta.mkdir(parents=True)
        shutil.copyfile(work/"java/pom.xml",meta/"pom.xml")
        (meta/"pom.properties").write_text(f"groupId=research.algorithms\nartifactId={slug}\nversion={version}\n")
        run([os.environ.get("JAR","jar"),"--create","--file",out/f"{slug}-{version}.jar","-C",classes,"."])
        files=sorted(p for p in out.iterdir() if p.is_file())
        if {p.suffix for p in files}!={".whl",".gem",".jar",".crate"} or len(files)!=4:
            raise ValueError(f"expected exactly four native products for {slug}")
        wheel=next(p for p in files if p.suffix==".whl")
        with ZipFile(wheel) as z:
            meta=BytesParser().parsebytes(z.read(next(n for n in z.namelist() if n.endswith(".dist-info/METADATA"))))
            if meta["Name"]!=slug or meta["Version"]!=version:raise ValueError("wheel identity mismatch")
        outputs={p.name:digest(p.read_bytes()) for p in files}
        for f in files:shutil.copyfile(f,cache/f.name)
        (cache/"native-build.json").write_text(json.dumps({"version":version,"source_sha256":sources,"package_sha256":outputs},indent=2,sort_keys=True)+"\n")


def products(leaf,version,cache,rebuild):
    record=cache/"native-build.json"
    if rebuild or not record.exists():build_native(leaf,version,cache)
    data=json.loads(record.read_text())
    if data["version"]!=version or data["source_sha256"]!=inputs(leaf):
        raise ValueError(f"native sources changed for {leaf.name}; rerun with --rebuild")
    artifacts={name:(cache/name).read_bytes() for name in data["package_sha256"]}
    if any(digest(b)!=data["package_sha256"][name] for name,b in artifacts.items()):
        raise ValueError(f"native package checksum mismatch for {leaf.name}")
    return artifacts


def native_source_paths(leaf):
    if leaf.name != "mean-width-pair-sort":
        return []
    return ["cpp/grid.hpp", "cpp/pairs.hpp", "cpp/sort.hpp",
            *["cpp/native/" + name for name in ("CMakeLists.txt","mean_width_pair_sort.cpp","mean_width_pair_sort.h",
                                                  "test_abi.c","test_python.py","test_ruby.rb")]]

def offline_readme(leaf,version,tag,commit,artifacts,pdf,lean):
    slug=leaf.name
    module=slug.replace("-","_")
    by_ext={Path(f).suffix:f for f in artifacts}
    cls=lean.stem
    dimension=leaf.parent.name
    java_api=f"research.algorithms.{dimension}.{cls}"
    optional_native = ("""

## Optional native path for Python or Ruby

The Python and Ruby packages include opt-in ABI 1 wrappers. Build the included platform-independent C++20 source locally with CMake 3.16+ and a C/C++ compiler. The default Python and Ruby functions work without this library.

```sh
cmake -S cpp/native -B native-build -DCMAKE_BUILD_TYPE=Release
cmake --build native-build --config Release
(cd native-build && ctest -C Release --output-on-failure)
```

Pass the shared-library path from the build to `mean_width_pair_sort_native.NativeMeanWidthPairSort.load(path)` in Python or `MeanWidthPairSort::Native.load(path)` after `require 'mean_width_pair_sort/native'` in Ruby. Ruby's optional loader requires Fiddle. With the wheel and gem installed, the two scripts in cpp/native test their loaders against the built shared library. No platform-specific binary is embedded.""" if slug=="mean-width-pair-sort" else "")
    commit_line = f" The tagged source commit is `{commit}`." if commit else ""
    return f"""# {slug} {version}

This release contains the four language packages, the research paper ({pdf.name}), and its self-contained Lean source ({lean.name}). The scoped source tag is `{tag}`.{commit_line} The repository is private. An authorized checkout supplies the benchmark code and full reproducibility materials.

## Verify

From the extracted directory, run `shasum -a 256 -c SHA256SUMS` on macOS or `sha256sum -c SHA256SUMS` on Linux. The checksum list covers every other file, including the package archives, research files and this README.

## Use offline

- **Python** — Run `python -m pip install --no-index --no-deps packages/{by_ext['.whl']}`, then `import {module}`.
- **Ruby** — Run `gem install --local --no-document packages/{by_ext['.gem']}`, then `require '{module}'`. The default implementation is available without a native extension.
- **Java** — Run `jshell --class-path packages/{by_ext['.jar']}` on JDK 17 or newer and enter `import {java_api};`. The JAR can also be included directly on a Java class path.
- **Rust** — Extract the crate with `tar -xzf packages/{by_ext['.crate']}`. In a Cargo consumer project use a local path dependency such as `{slug} = {{ path = "/absolute/path/to/{slug}-{version}" }}` under `[dependencies]`. Then use the library as `{module}`. Core packages consume only the standard library.
- **Lean** — With Lean 4.36.0 installed, run `lean -DwarningAsError=true {lean.name}` from this directory.

The paper records tested inputs and limitations. The packages operate on unsigned 64-bit keys, with their public call conventions documented in the tagged source.{optional_native}
""".encode()


def zip_bytes(path,files):
    with ZipFile(path,"w",compression=ZIP_DEFLATED,compresslevel=9) as archive:
        for name,data in sorted(files.items()):
            entry=ZipInfo(name,(1980,1,1,0,0,0))
            entry.compress_type=ZIP_DEFLATED
            entry.external_attr=0o100644<<16
            archive.writestr(entry,data,compresslevel=9)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--packages",type=Path,help="native package cache; default beside output")
    parser.add_argument("--rebuild",action="store_true",help="rebuild even when package inputs are unchanged")
    parser.add_argument("--require-tags",action="store_true")
    parser.add_argument("--algorithm", action="append", help="build the named algorithm; repeat for multiple packages")
    args=parser.parse_args()
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
    cache=(args.packages or out.parent/"release-native-packages").resolve()
    leaves=algorithms()
    names = {leaf.name for leaf in leaves}
    requested = set(args.algorithm or names)
    if not requested or requested - names:
        parser.error("select at least one known algorithm")
    leaves = [leaf for leaf in leaves if leaf.name in requested]
    for leaf in leaves:
        version,tag,commit=verify(leaf,require_tag=args.require_tags)
        pdf,=leaf.glob("*.pdf"); lean,=leaf.glob("*.lean")
        if commit:
            for rel in [*inputs(leaf),*native_source_paths(leaf),pdf.name,lean.name]:
                full=leaf/rel
                blob=subprocess.check_output(["git","-C",str(ROOT),"show",f"{commit}:{full.relative_to(ROOT).as_posix()}"])
                if blob!=full.read_bytes():
                    raise ValueError(f"{full.relative_to(ROOT)} differs from the tagged commit {tag}")
        packages=products(leaf,version,cache/tag,args.rebuild)
        files={"packages/"+n:b for n,b in packages.items()}
        files[pdf.name]=pdf.read_bytes();files[lean.name]=lean.read_bytes()
        for rel in native_source_paths(leaf):
            files[rel]=(leaf/rel).read_bytes()
        files["README.md"]=offline_readme(leaf,version,tag,commit,packages,pdf,lean)
        files["SHA256SUMS"]="".join(f"{digest(data)}  {name}\n" for name,data in sorted(files.items())).encode()
        temp=out/f"{tag}.tmp";final=out/f"{tag}.zip"
        zip_bytes(temp,files)
        with ZipFile(temp) as archive:
            assert archive.testzip() is None and set(archive.namelist())==set(files)
            assert all(archive.read(n)==b for n,b in files.items())
        temp.replace(final)
        print(f"{final.name}  {digest(final.read_bytes())}")


if __name__=="__main__":
    main()
