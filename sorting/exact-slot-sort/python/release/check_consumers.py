"""Smoke-test the actual installed contents of each qualified language ZIP offline."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from build_bundles import cpp_header, native_python, package_name, run, tar_members, verify_archive, zip_members
from verify_release import local_ports, module_path, options, ports


def write_files(root, contents):
    for name, data in contents.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def ruby_env(work):
    gem_path = subprocess.check_output([os.environ.get("RUBY", "ruby"), "-e", 'print Gem.path.join(File::PATH_SEPARATOR)'],
                                       text=True)
    gems = str(work / "installed")
    return dict(os.environ, GEM_HOME=gems, GEM_PATH=gems + os.pathsep + gem_path, RUBYLIB="")


def native_library(work):
    cmake = os.environ.get("CMAKE", "cmake")
    build = work / "build"
    run([cmake, "-S", work / "cpp/native", "-B", build, "-DCMAKE_BUILD_TYPE=Release"])
    run([cmake, "--build", build, "--config", "Release"])
    ctest = Path(cmake).with_name("ctest") if Path(cmake).parent != Path(".") else "ctest"
    run([ctest, "-C", "Release", "--output-on-failure"], build)
    candidates = [p for p in build.rglob("*") if
                  p.name in {"libmean_width_pair_sort_v1.so", "libmean_width_pair_sort_v1.dylib",
                             "mean_width_pair_sort_v1.dll", "libmean_width_pair_sort_v1.dll"}]
    if len(candidates) != 1:
        raise ValueError(f"expected a shared library, found {candidates}")
    return candidates[0]


def consume(port, assets, root):
    archive = assets / (port.asset_stem + ".zip")
    verify_archive(archive, port, root)
    with TemporaryDirectory() as temp:
        work = Path(temp)
        write_files(work, zip_members(archive.read_bytes()))
        product = work / "packages" / package_name(port)
        slug = port.leaf.name
        module = slug.replace("-", "_")
        cls = "".join(part.title() for part in slug.split("-"))
        sort = port.leaf.parent.name == "sorting"
        profile = slug.endswith("-profile")
        native = (work / "cpp/native").exists()
        if port.language == "python":
            target = work / "installed"
            build_flags = ["--no-build-isolation"] if native_python(port) else []
            run([sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--no-index",
                 "--no-deps", *build_flags, "--target", target, product], cwd=work)
            prefix = f"import sys;sys.path.insert(0,{str(target)!r});import {module} as m;"
            check = ("a=[2**64-1,2,0,2];m.sort_in_place(a);assert a==[0,2,2,2**64-1]"
                     if sort else "assert m.count([4,6],5,1)==2 and m.count([6,6],5,1)==0")
            if profile:
                check = "assert m.profile([0,0,1,3],3)==[(2,1),(3,2)] and m.profile([],7)==[(0,7)]"
            if native_python(port):
                check = (
                    "import numpy as np; from importlib.metadata import version;"
                    f"assert version({slug!r})=={port.version!r};"
                    "a=np.array([20,4,1,2,1],dtype=np.uint32);"
                    "assert m.select_native(a,(2,3,3,3)).tolist()==[2,4,4,4];"
                    "b=np.array([2**32-1,256,255,0],dtype=np.uint32);"
                    "assert m.select_native(b,(3,0,2,1)).tolist()==[2**32-1,0,256,255]"
                )
            run([sys.executable, "-I", "-c", prefix + check], work)
            if native:
                lib = native_library(work)
                script = work / "cpp/native/test_python.py"
                run([sys.executable, "-I", "-c", prefix + "import runpy;runpy.run_path(sys.argv.pop(1))",
                     script, lib], work)
        elif port.language == "ruby":
            env = ruby_env(work)
            run([env.get("GEM", "gem"), "install", "--local", "--no-document", "--install-dir", env["GEM_HOME"],
                 product], work, env)
            prefix = f"gem({slug!r}, '={port.version}');require {module!r};"
            check = (f"a=[2**64-1,2,0,2];{cls}.sort!(a);raise unless a==[0,2,2,2**64-1]"
                     if sort else f"raise unless {cls}.count([4,6],5,1)==2 && {cls}.count([6,6],5,1)==0")
            if profile:
                check = f"raise unless {cls}.profile([0,0,1,3],3)==[[2,1],[3,2]] && {cls}.profile([],7)==[[0,7]]"
            run([env.get("RUBY", "ruby"), "-e", prefix + check], work, env)
            if native:
                lib = native_library(work)
                run([env.get("RUBY", "ruby"), "-e", prefix + "load ARGV.shift",
                     work / "cpp/native/test_ruby.rb", lib], work, env)
        elif port.language == "java":
            check = (f"long[] a={{-1L,2,0,2}}; {cls}.sort(a); if (!java.util.Arrays.equals(a,new long[]{{0,2,2,-1L}})) throw new AssertionError();"
                     if sort else f"if ({cls}.count(new long[]{{4,6}},5,1)!=2 || {cls}.count(new long[]{{6,6}},5,1)!=0) throw new AssertionError();")
            if profile:
                check = (f"long[] h = {cls}.profile(new long[]{{0,0,1,3}},3); "
                         "if (!java.util.Arrays.equals(h,new long[]{2,1,3,2})) throw new AssertionError();")
            program = work / "Use.java"
            program.write_text(f"import research.algorithms.{port.leaf.parent.name}.{cls};\n" +
                               "class Use { public static void main(String[] args) { " + check + " } }")
            run([os.environ.get("JAVAC", "javac"), "--release", "17", "-cp", product, program], work)
            run([os.environ.get("JAVA", "java"), "-cp", os.pathsep.join((str(work), str(product))), "Use"], work)
        elif port.language == "go":
            dep = work / "dependency"
            write_files(dep, zip_members(product.read_bytes()))
            go = os.environ.get("GO", "go")
            env = dict(os.environ, GOPROXY="off", GOSUMDB="off", GOWORK="off", GOTOOLCHAIN="local",
                       GOMODCACHE=str(work / "empty-module-cache"))
            run([go, "test", "-count=1", "-mod=readonly", "./..."], dep, env)
            consumer = work / "app"
            consumer.mkdir()
            path = module_path(port.leaf, port.version)
            # Use the declared minimum Go version so the external main module can build read-only.
            go_version = json.loads(subprocess.check_output([go, "mod", "edit", "-json"], cwd=dep, env=env))["Go"]
            (consumer / "go.mod").write_text(f"module example/consumer\n\ngo {go_version}\n"
                                             f"require {path} v{port.version}\n"
                                             f"replace {path} v{port.version} => ../dependency\n")
            body = ('a := []uint64{^uint64(0), 2, 0, 2}; alg.Sort(a); '
                    'if a[0] != 0 || a[1] != 2 || a[2] != 2 || a[3] != ^uint64(0) { panic("incorrect sort") }'
                    if sort else 'if alg.Count([]uint64{4,6},5,1) != 2 || alg.Count([]uint64{6,6},5,1) != 0 { panic("incorrect count") }')
            if profile:
                body = ('h := alg.Profile([]uint64{0,0,1,3},3); '
                        'if len(h)!=2 || h[0].Peak!=2 || h[0].Phases!=1 || h[1].Peak!=3 || h[1].Phases!=2 { panic("incorrect profile") }')
            (consumer / "main.go").write_text(f'package main\nimport alg "{path}"\nfunc main() {{ {body} }}\n')
            run([go, "run", "-mod=readonly", "."], consumer, env)
        elif port.language == "rust":
            write_files(work, tar_members(product.read_bytes()))
            dep = slug + "-" + port.version
            (work / "Cargo.toml").write_text('[package]\nname="release-consumer"\nversion="0.0.0"\nedition="2021"\n' +
                                             f'[dependencies]\n{slug}={{path="{dep}"}}\n')
            (work / "src").mkdir()
            check = (f"let mut a=[u64::MAX,2,0,2]; {module}::sort(&mut a); assert_eq!(a,[0,2,2,u64::MAX]);"
                     if sort else f"assert_eq!({module}::count(&[4,6],5,1),2); assert_eq!({module}::count(&[6,6],5,1),0);")
            if profile:
                check = f"assert_eq!({module}::profile(&[0,0,1,3],3),vec![(2,1),(3,2)]);"
            (work / "src/main.rs").write_text("fn main() { " + check + " }\n")
            run([os.environ.get("CARGO", "cargo"), "run", "--offline", "--quiet"], work,
                dict(os.environ, CARGO_HOME=str(work / "empty-cargo-home")))
            if (work / dep / "tests").is_dir():
                run([os.environ.get("CARGO", "cargo"), "test", "--release", "--offline", "--quiet"],
                    work / dep, dict(os.environ, CARGO_HOME=str(work / "empty-cargo-home")))
        else:
            write_files(work / "headers", zip_members(product.read_bytes()))
            source = work / "check.cpp"
            if profile:
                source.write_text(f'#include "{cpp_header(port.leaf)}"\n#include <array>\n'
                                  'int main() { std::array<std::uint64_t,4> xs{0,0,1,3}; '
                                  f'auto h = research::algorithms::intervals::{module}(xs,3); '
                                  'return h.size()!=2 || h[0].first!=2 || h[0].second!=1 || '
                                  'h[1].first!=3 || h[1].second!=2; }\n')
            elif sort:
                fn = {"exact-slot-sort": "grid_sort", "one-spill-sort": "grid_one_spill"}.get(slug, module)
                source.write_text('#include "sort.hpp"\n#include <limits>\nint main() { using namespace sorting_research; '
                                  'Key hi=std::numeric_limits<Key>::max(); Keys a{hi,2,0,2}; ' +
                                  f'{fn}(a); return a != Keys{{0,2,2,hi}}; }}\n')
            else:
                fn = {"cadence-fold-counter": "cadence_fold_count"}.get(slug, module)
                source.write_text(f'#include "{cpp_header(port.leaf)}"\n#include <array>\n'
                                  'int main() { std::array<std::uint64_t,2> xs{4,6}; '
                                  f'return research::algorithms::intervals::{fn}(xs,5,1) != 2; }}\n')
            app = work / "consumer"
            run([os.environ.get("CXX", "c++"), "-std=c++20", "-I", work / "headers/include", source, "-o", app], work)
            run([app], work)
            if (work / "headers/test.cpp").is_file():
                run([os.environ.get("CXX", "c++"), "-std=c++20", "-O2", "-I", work / "headers/include",
                     work / "headers/test.cpp", "-o", work / "package-test"], work)
                run([work / "package-test"], work)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options(parser)
    parser.add_argument("--assets", type=Path, required=True)
    args = parser.parse_args()
    if not args.assets.is_dir():
        parser.error("--assets must name an existing directory")
    chosen = ports(args)
    for port in local_ports(chosen, args, "check_consumers.py", ["--assets", args.assets.resolve()]):
        consume(port, args.assets.resolve(), args.root.resolve())
        print(f"PASS {port.tag}", flush=True)
    print(f"{len(chosen)} qualified package consumers passed")


if __name__ == "__main__":
    main()
