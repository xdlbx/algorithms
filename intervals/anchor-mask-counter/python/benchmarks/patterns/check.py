"""Check the Lean pattern construction against all four public counting implementations."""
import csv
import hashlib
import os
from pathlib import Path
import random
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
LEAF = HERE.parents[2]
sys.path.insert(0, str(LEAF / "python"))
from anchor_mask_counter import count

MAX = 2**64 - 1
HEADER = struct.Struct(">QI")
PROFILES = ("small-universe", "translated-high-coordinates", "64-bits")

def masks(profile):
    if profile != "64-bits":
        for d in range(1,11):
            for mask in range(1 << d):
                yield d,mask
        return
    boundary = (0,1,1<<63,MAX,0xaaaaaaaaaaaaaaaa,0x5555555555555555)
    rng = random.Random(20261128)
    values = [*boundary, *(rng.getrandbits(64) for _ in range(128))]
    assert len(set(values)) == len(values)
    for mask in values:
        yield 64,mask

def build(profile, file):
    expected=bytearray()
    actual=bytearray()
    patterns=0
    for d,mask in masks(profile):
        patterns+=1
        if profile=="small-universe":
            w,origin=17,0
        else:
            w=257 if profile=="translated-high-coordinates" else MAX//(3+4*d+2)
            ceiling=MAX-(3+4*d)*w-d
            origin=(ceiling//w-1)*w+(w-1-d//2)
        keys=[origin,origin+d]
        for bit in range(d):
            x=origin+(3+4*bit)*w+(bit+1)
            keys.extend((x,x+w-1+((mask>>bit)&1)))
        # Check prefix phase membership independently by direct bucket occupancy.
        candidates=range(w) if profile=="small-universe" else [(origin+r)%w for r in range(1,d+1)]
        actual_phases={p for p in candidates if len({(x-p)//w for x in keys})==len(keys)}
        wanted={(origin+r)%w for r in range(1,d+1) if (mask>>(r-1))&1}
        assert actual_phases==wanted
        for r in range(d+1):
            probe=origin+(3+4*d)*w+r
            data=keys if not r else keys+[probe-1,probe]
            assert data==sorted(data) and 0<=data[0]<=data[-1]<=MAX
            answer=mask.bit_count() if not r else (mask>>(r-1))&1
            expected.append(answer)
            actual.append(count(data,w,1))
            file.write(HEADER.pack(w,len(data)))
            file.write(struct.pack(f">{len(data)}Q",*data))
    assert expected==actual
    return patterns, bytes(expected)

def main():
    run=lambda args:subprocess.run(args,check=True)
    digest=lambda data:hashlib.sha256(data).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        build_dir=Path(tmp)
        javac=os.getenv("JAVAC","javac"); java=os.getenv("JAVA","java"); rustc=os.getenv("RUSTC","rustc")
        run([javac,"-d",build_dir,LEAF/"java/AnchorMaskCounter.java",HERE/"PatternReader.java"])
        rlib=build_dir/"libanchor_mask_counter.rlib"
        run([rustc,"--edition=2021","-O","--crate-type=lib","--crate-name","anchor_mask_counter",
             LEAF/"rust/src/lib.rs","-o",rlib])
        reader=build_dir/"pattern-reader"
        run([rustc,"--edition=2021","-O",HERE/"pattern_reader.rs","--extern",f"anchor_mask_counter={rlib}","-o",reader])
        commands={"java":[java,"-cp",build_dir,"PatternReader"], "rust":[reader],
                  "ruby":[os.getenv("RUBY","ruby"),HERE/"pattern_reader.rb"]}
        rows=[]
        for profile in PROFILES:
            path=build_dir/"patterns.bin"
            with path.open("wb") as f:
                n,expected=build(profile,f)
            for language,cmd in commands.items():
                answer=subprocess.check_output([*cmd,path])
                if answer!=expected: raise AssertionError((profile,language,"output mismatch"))
            rows.append(dict(profile=profile,patterns=n,cases=len(expected),fixture_bytes=path.stat().st_size,
                             inputs_sha256=digest(path.read_bytes()),answers_sha256=digest(expected),
                             python="pass",java="pass",rust="pass",ruby="pass"))
        with (HERE/"checks.csv").open("w",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
            writer.writeheader();writer.writerows(rows)
    print(f"{sum(r['cases'] for r in rows):,} correctness cases per language.")
if __name__=="__main__":
    main()
