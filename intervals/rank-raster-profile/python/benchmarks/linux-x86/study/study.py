"""Run the frozen x86-64 shipped-source portability challenge on a dedicated VM."""
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import struct
import subprocess
import sys
import tempfile
from time import gmtime, strftime

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LEAF = ROOT / "intervals/rank-raster-profile"
CORPUS = LEAF / "python/benchmarks/corpus/fixtures"
PANEL = {
    "cpp": "package-rank hist-prefix stream8-u16 stream8-u32 explicit4-u16 explicit4-u32 explicit8-u16 explicit8-u32 explicit16-u16 explicit16-u32 explicit8-u16-sse2 explicit8-u32-sse2".split(),
    "rust": "package-rank freq16x8 freq16x16 freq16-vector8 freq16-special4 freq16-special8 freq-lanes4 freq-lanes8 explicit8-u16 explicit8-u16-sse2".split()
}
WIDTH = {"cpp": 300, "rust": 60}
ROUNDS = 3


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        w=csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def text_cmd(*args):
    return subprocess.check_output(args, text=True).strip()


def check_seal():
    rows=read(HERE / "source-sha256.csv")
    for row in rows:
        path = ROOT / row["path"]
        if hashlib.sha256(path.read_bytes()).hexdigest()!=row["sha256"]:
            raise ValueError(f"Changed frozen file {path}")


def build(tmp):
    cc = os.getenv("CXX", "clang++")
    rustc = os.getenv("RUSTC", "rustc")
    native = LEAF / "python/benchmarks/native"
    includes = [LEAF/"cpp", ROOT/"intervals/peak-pair-profile/python/benchmarks/native", native, native/"explicit-streams"]
    subprocess.run([cc,"-O3","-march=native","-std=c++20",
                    *(f"-I{i}" for i in includes), HERE/"cpp/main.cpp","-o",tmp/"cpp"],check=True)
    flags=[rustc,"--edition=2021","-C","opt-level=3","-C","target-cpu=native"]
    lib=tmp/"librank_raster_profile.rlib"
    subprocess.run([*flags,"--crate-type=rlib","--crate-name","rank_raster_profile",
                    LEAF/"rust/src/lib.rs","-o",lib],check=True)
    subprocess.run([*flags, HERE/"rust/main.rs","--extern",f"rank_raster_profile={lib}","-o",tmp/"rust"],check=True)


def fixtures(tmp):
    manifests = read(CORPUS/"manifest.csv")
    answers = {(v["id"],v["w"]):v["profile"] for v in read(CORPUS/"answers.csv")}
    rows = [r for r in manifests if int(r["w"]) in set(WIDTH.values())]
    assert len(rows)==32 and len({r["id"] for r in rows})==16
    for r in rows:
        raw=gzip.decompress((CORPUS/(r["path"]+".gz")).read_bytes())
        assert hashlib.sha256(raw).hexdigest()==r["sha256"]
        keys=struct.unpack("<32768Q",raw)
        assert r["n"]=="32768" and all(x<=y for x,y in zip(keys, keys[1:]))
        phases=answers[r["id"],r["w"]]
        assert sum(int(pair.split(":")[1]) for pair in phases.split("|"))==int(r["w"])
        r["profile"]=phases
        path=tmp/r["id"];path.write_bytes(raw)
    return rows


def environment(worker,out):
    env = {k:os.getenv(k,"") for k in ("GITHUB_REPOSITORY","GITHUB_RUN_ID","GITHUB_RUN_ATTEMPT","GITHUB_SHA","ImageOS","ImageVersion","RUNNER_NAME","RUNNER_ARCH")}
    env.update(worker=worker,utc=strftime("%Y-%m-%dT%H:%M:%SZ",gmtime()),platform=platform.platform(),
               python=sys.version,compiler=text_cmd(os.getenv("CXX","clang++"),"--version"),
               rustc=text_cmd(os.getenv("RUSTC","rustc"),"-Vv"),cpu=text_cmd("lscpu"),
               kernel=text_cmd("uname","-a"), checkout=text_cmd("git","rev-parse","HEAD"),
               cpp_flags="-O3 -march=native -std=c++20",rust_flags="-C opt-level=3 -C target-cpu=native --edition=2021")
    if hasattr(os,"sched_getaffinity"):
        original=sorted(os.sched_getaffinity(0))
        os.sched_setaffinity(0,[original[0]])
        env.update(eligible_logical_cpus=original,pinned_logical_cpu=original[0])
    (out/"environment.json").write_text(json.dumps(env,indent=2)+"\n")


def worker_run(worker,out):
    if worker not in ("A","B") or (platform.system(),platform.machine())!=("Linux","x86_64"):
        raise ValueError("Official timing requires the Linux x86-64 worker")
    out.mkdir(parents=True,exist_ok=True)
    check_seal()
    environment(worker,out)
    with tempfile.TemporaryDirectory() as work:
        tmp=Path(work); build(tmp); rows=fixtures(tmp)
        plan=[]
        for rep in range(1, ROUNDS+1):
            pairs=[(lang,r) for lang in PANEL for r in rows if int(r["w"])==WIDTH[lang]]
            random.Random(f"rankrr/x86/2187/{worker}/{rep}").shuffle(pairs)
            for lang,r in pairs:
                methods=PANEL[lang].copy()
                random.Random(f"rankrr/x86/8213/{worker}/{rep}/{lang}/{r['id']}").shuffle(methods)
                for i,method in enumerate(methods):
                    plan.append(dict(worker=worker,round=rep,language=lang,stage=r["stage"],id=r["id"],n=r["n"],w=r["w"],
                                     method=method,order=i,sha256=r["sha256"],profile=r["profile"]))
        write_csv(out/"schedule.csv",plan)
        with (out/"timings.csv").open("w",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=[*plan[0],"elapsed_ns","calls","verified"],lineterminator="\n")
            writer.writeheader()
            for row in plan:
                lang=row["language"]
                ns,calls=map(int,text_cmd(tmp/lang,tmp/row["id"],row["w"],row["profile"],row["method"]).split(","))
                assert ns>=5_000_000 and calls>=8
                writer.writerow({**row,"elapsed_ns":ns,"calls":calls,"verified":1})


if __name__=="__main__":
    worker_run(sys.argv[1],Path(sys.argv[2]))
