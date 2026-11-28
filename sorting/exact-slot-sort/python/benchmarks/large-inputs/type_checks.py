"""Probe public key contracts and check order-preserving encodings without modifying a sorter."""
import argparse
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import re
from generate import encode_signed, decode_signed, encode_float, decode_float, encode_id, F64, SIGN, MASK

HERE=Path(__file__).resolve().parent
SORTING=HERE.parents[3]
sys.path.insert(0,str(HERE.parent))
from support import FOLDERS, load


def portable_encoding_checks():
    signed=[-SIGN,-SIGN+1,-2,-1,0,1,2,SIGN-1]
    assert [decode_signed(k) for k in sorted(map(encode_signed,reversed(signed)))]==signed
    floats=[-sys.float_info.max,-1.0,-sys.float_info.min,-5e-324,-0.0,0.0,5e-324,sys.float_info.min,1.0,sys.float_info.max]
    actual=[F64.pack(decode_float(k)) for k in sorted(map(encode_float,reversed(floats)))]
    assert actual==[F64.pack(v) for v in floats]
    ids=[b"00000000",b"00000009",b"00000010",b"007ABCDZ",b"ZZZZZZZZ"]
    assert sorted(ids)==[k.to_bytes(8,"big") for k in sorted(map(encode_id,reversed(ids)))]
    for value,fn in ((SIGN,encode_signed),(-SIGN-1,encode_signed),(math.nan,encode_float),
                     (math.inf,encode_float),(-math.inf,encode_float),(b"short",encode_id),
                     (b"012345678",encode_id),(b"1234567\xff",encode_id)):
        try:
            fn(value)
        except ValueError:
            continue
        raise AssertionError(f"unsupported encoding accepted: {value!r}")


def dynamic_python():
    samples={"uint64_extremes":[MASK,SIGN,0,1,SIGN-1,MASK-1],
             "raw_float":[3.25,-1.5,0.0],"raw_text":["ZZ","AA","AB"],
             "negative_integer":[-3,0,-1],"above_uint64":[MASK+1,0,MASK]}
    for method in FOLDERS:
        for kind,source in samples.items():
            a=list(source)
            try:
                route=load(method)(a)
                result="returned_sorted" if a==sorted(source) else "returned_other_order"
            except Exception as e:
                route=""
                result=type(e).__name__
            if kind=="uint64_extremes":assert result=="returned_sorted"
            yield ["python",method,kind,"supported" if kind=="uint64_extremes" else "outside_contract",result,route]


def dynamic_ruby(ruby):
    script=r'''
require 'json'
require ARGV.fetch(0)
top=(1<<64)-1
cases={'uint64_extremes'=>[top,1<<63,0,1,(1<<63)-1,top-1],
       'raw_float'=>[3.25,-1.5,0.0],'raw_text'=>%w[ZZ AA AB],
       'negative_integer'=>[-3,0,-1],'above_uint64'=>[top+1,0,top]}
SORTERS.each do |method,sorter|
  cases.each do |kind,source|
    data=source.dup
    begin
      route=sorter.sort!(data)
      outcome=data==source.sort ? 'returned_sorted' : 'returned_other_order'
    rescue StandardError=>e
      route=''
      outcome=e.class.name
    end
    raise 'valid input failed' if kind=='uint64_extremes' && outcome!='returned_sorted'
    puts JSON.generate(['ruby',method,kind,kind=='uint64_extremes' ? 'supported' : 'outside_contract',outcome,route])
  end
end
'''
    result=subprocess.run([ruby,"-e",script,str(SORTING/"exact-slot-sort/ruby/benchmarks/support.rb")],
                          capture_output=True,text=True,check=True)
    yield from (json.loads(line) for line in result.stdout.splitlines())


def static_rust(rustc,work):
    files=[(method,SORTING/folder/"rust/src/lib.rs") for method,folder in FOLDERS.items()]
    imports="\n".join(f'#[path = "{p}"] mod m{i};' for i,(_,p) in enumerate(files))
    def compile_kind(expression,do_run=False):
        calls=[]
        for i,_ in enumerate(files):
            if do_run:
                calls.append(f'{{ let mut a={expression}; m{i}::sort(&mut a); assert!(a.windows(2).all(|p|p[0]<=p[1])); }}')
            else:
                calls.append(f'm{i}::sort(&mut {expression});')
        source=work/"probe.rs"
        source.write_text(imports+"\nfn main() {\n"+"\n".join(calls)+"\n}\n")
        target=work/"rust-probe"
        proc=subprocess.run([rustc,"--edition=2021",str(source),"-o",str(target)],capture_output=True,text=True)
        if do_run:
            assert proc.returncode==0,proc.stderr
            subprocess.run([str(target)],check=True)
        else:
            assert proc.returncode!=0 and proc.stderr.count("error[E0308]")==len(files),proc.stderr
    compile_kind("[u64::MAX,1u64<<63,0,1,(1u64<<63)-1]",True)
    for method,_ in files:yield ["rust",method,"uint64_extremes","supported","returned_sorted",""]
    for kind,expr in (("raw_float","[3.25f64,-1.5,0.0]"),("raw_text",'["ZZ","AA","AB"]')):
        compile_kind(expr)
        for method,_ in files:yield ["rust",method,kind,"outside_contract","compiler_type_mismatch",""]


def static_java(javac,java,work):
    files=[(method,next((SORTING/folder/"java").glob("*.java"))) for method,folder in FOLDERS.items()]
    qualified=[]
    for _,p in files:
        package=re.search(r"^package ([\w.]+);",p.read_text(),re.MULTILINE)
        qualified.append((package.group(1)+"." if package else "")+p.stem)
    for kind,expr in (("uint64_extremes","long[] a={-1L,Long.MIN_VALUE,0L,1L,Long.MAX_VALUE}"),
                      ("raw_float","double[] a={3.25,-1.5,0.0}"),("raw_text",'String[] a={"ZZ","AA","AB"}')):
        calls=[]
        for klass in qualified:
            calls.append("{ "+expr+"; "+klass+".sort(a); "+
                ("for(int j=1;j<a.length;j++) if(Long.compareUnsigned(a[j-1],a[j])>0) throw new AssertionError();" if kind=="uint64_extremes" else "")+" }")
        source=work/"Probe.java"
        source.write_text("public class Probe { public static void main(String[] args) {\n"+"\n".join(calls)+"\n}}\n")
        proc=subprocess.run([javac,"-d",str(work),*[str(p) for _,p in files],str(source)],capture_output=True,text=True)
        if kind=="uint64_extremes":
            assert proc.returncode==0,proc.stderr
            subprocess.run([java,"-cp",str(work),"Probe"],check=True)
        else:
            assert proc.returncode!=0 and proc.stderr.count("incompatible types")==len(files),proc.stderr
        for method,_ in files:
            yield ["java",method,kind,"supported" if kind=="uint64_extremes" else "outside_contract",
                   "returned_sorted" if kind=="uint64_extremes" else "compiler_type_mismatch",""]


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--ruby",default="ruby");p.add_argument("--rustc",default="rustc")
    p.add_argument("--java",default="java");p.add_argument("--javac",default="javac")
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    portable_encoding_checks()
    with TemporaryDirectory() as temp:
        work=Path(temp)
        rows=[*dynamic_python(),*dynamic_ruby(args.ruby),*static_rust(args.rustc,work),*static_java(args.javac,args.java,work)]
    with args.output.open("w",newline="") as out:
        writer=csv.writer(out)
        writer.writerow(("language","method","probe","contract","observed","route"))
        writer.writerows(rows)
    print(f"{len(rows)} key-contract probes passed, including compile-time and encoded-order checks.")


if __name__=="__main__":
    main()
