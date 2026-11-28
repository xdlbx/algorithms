"""Build all source ports, run the corpus without a timer, and summarize exact checks."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

import generate

HERE=Path(__file__).resolve().parent
PORTS=("cpp","java","rust","python","ruby")
NATIVE={"cpp":"C ABI 1","python":"ctypes ABI 1","ruby":"Fiddle ABI 1"}


def sha_file(path):
    digest=sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024**2),b""):
            digest.update(chunk)
    return digest.hexdigest()


def writer(path,columns,rows):
    with path.open("w",newline="") as stream:
        out=csv.DictWriter(stream,columns,lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def commands(repo,dest):
    build=dest/"build";build.mkdir(exist_ok=True)
    cxx=os.environ.get("CXX","c++");rustc=os.environ.get("RUSTC","rustc")
    abi=repo/"sorting/mean-width-pair-sort/cpp/native/mean_width_pair_sort.cpp"
    lib=build/("public-native.dylib" if sys.platform=="darwin" else "public-native.so")
    subprocess.run([cxx,"-std=c++20","-O2","-fPIC","-shared",abi,"-o",lib],check=True)
    subprocess.run([cxx,"-std=c++20","-O2","-I",repo/"sorting",HERE/"check_cpp.cpp",abi,"-o",build/"check-cpp"],check=True)
    classes=build/"classes";classes.mkdir(exist_ok=True)
    sources=[repo/"sorting"/a/"java"/("".join(w.capitalize() for w in a.split("-"))+".java") for a in generate.METHODS]
    subprocess.run([os.environ.get("JAVAC","javac"),"-d",classes,*sources,HERE/"CheckSorts.java"],check=True)
    crates=[]
    for name in generate.METHODS:
        crate=name.replace("-","_");rlib=build/f"lib{crate}.rlib"
        subprocess.run([rustc,"--edition=2021","-O","--crate-name",crate,"--crate-type=rlib",
                        repo/"sorting"/name/"rust/src/lib.rs","-o",rlib],check=True)
        crates.extend(("--extern",f"{crate}={rlib}"))
    subprocess.run([rustc,"--edition=2021","-O",HERE/"check_rust.rs",*crates,"-o",build/"check-rust"],check=True)
    binary=dest/"corpus.bin"
    return {"cpp":[build/"check-cpp",binary],"java":[os.environ.get("JAVA","java"),"-Xmx1g","-cp",classes,"CheckSorts",binary],
            "rust":[build/"check-rust",binary],"python":[sys.executable,HERE/"check_python.py",repo,binary,lib],
            "ruby":[os.environ.get("RUBY","ruby"),HERE/"check_ruby.rb",repo,binary,lib]}


def summarize(dest,repo):
    with (dest/"manifest.csv").open() as f: cases=list(csv.DictReader(f))
    assert [int(r["case"]) for r in cases]==list(range(len(cases)))
    counts=Counter();family_counts=Counter();rows=[]
    for port in PORTS:
        labels=list(generate.METHODS)+(["mean-width-pair-sort"] if port in NATIVE else [])
        with (dest/f"{port}-checked.csv").open() as f:
            actual=list(csv.reader(f))
        if len(actual)!=len(cases):raise ValueError(f"incomplete {port} run")
        for case,returned in zip(cases,actual):
            if returned!=[case["case"], *(case[k] for k in labels)]:
                raise ValueError((port,case["case"],returned))
            for i,route in enumerate(returned[1:]):
                counts[port,i,route]+=1
                family_counts[port,i,case["family"]]+=1
        for i,algo in enumerate(labels):
            methods={route:counts[port,i,route] for route in generate.ROUTES}
            rows.append(dict(language=port,algorithm=algo,entry="source" if i<5 else NATIVE[port],
                             full_sequence_matches=len(cases),route_matches=sum(methods.values()),
                             million_cases=sum(int(c["n"])>=2**20 for c in cases),**methods))
    writer(dest/"port-results.csv",rows[0].keys(),rows)
    families=[]
    for family in sorted({c["family"] for c in cases}):
        match=[c for c in cases if c["family"]==family]
        assert all(family_counts[port,i,family]==len(match) for port in PORTS for i in range(6 if port in NATIVE else 5))
        families.append(dict(family=family,cases=len(match),shortest=min(int(c["n"]) for c in match),
                             longest=max(int(c["n"]) for c in match),key_visits_per_port=sum(int(c["n"]) for c in match),
                             tested_entries=len(rows)))
    writer(dest/"family-coverage.csv",families[0].keys(),families)
    hashes={"corpus.bin":sha_file(dest/"corpus.bin"),"manifest.csv":sha_file(dest/"manifest.csv")}
    for name in ("seconds.bin","centivolts.bin"):
        hashes["uci-source/"+name]=sha_file(repo/"sorting/exact-slot-sort/python/benchmarks/fixtures/source"/name)
    rec=dict(format="SRTQA001",cases=len(cases),entries=len(rows),full_sequence_matches=len(cases)*len(rows),
             per_entry_input_keys=sum(int(c["n"]) for c in cases),largest=max(int(c["n"]) for c in cases),
             valid_input_route_disagreements=0,sha256=hashes)
    (dest/"verification.json").write_text(json.dumps(rec,indent=2)+"\n")
    print(json.dumps(rec))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("repo",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--reuse-fixtures",action="store_true",help="reuse corpus.bin and manifest.csv already at output")
    args=p.parse_args();repo=args.repo.resolve();dest=args.output.resolve();dest.mkdir(parents=True,exist_ok=True)
    if not args.reuse_fixtures:generate.main(repo,dest)
    for language,cmd in commands(repo,dest).items():
        print("Checking",language,flush=True)
        with (dest/f"{language}-checked.csv").open("w") as log:
            subprocess.run(cmd,stdout=log,check=True)
    library=dest/"build"/("public-native.dylib" if sys.platform=="darwin" else "public-native.so")
    with (dest/"native-edges.csv").open("w") as edges:
        edges.write("entry,scenario,observed,check\n")
        edges.flush()
        subprocess.run([sys.executable,HERE/"native_edges.py",repo,library],stdout=edges,check=True)
        subprocess.run([os.environ.get("RUBY","ruby"),HERE/"native_edges.rb",repo,library],stdout=edges,check=True)
    summarize(dest,repo)


if __name__=="__main__":
    main()
