"""Build source-mode language adapters from the specified research checkout and toolchain."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

D=Path(__file__).resolve().parents[1]
ROOT=Path(os.environ['ALGORITHMS_ROOT']).resolve()
CXX=os.environ.get('CXX','c++');JAVAC=os.environ.get('JAVAC','javac');RUSTC=os.environ.get('RUSTC','rustc');GO=os.environ.get('GO','go')
def run(args,**kwargs):subprocess.run(args,check=True,**kwargs)
B=D/'bin';B.mkdir(exist_ok=True)
up=D/'upstream'
run([CXX,'-std=c++20','-O3','-DNDEBUG','-pthread','-I'+str(ROOT),'-I'+str(up),'-I'+str(up/'parlaylib/include'),D/'src/cpp.cpp','-o',B/'cpp'])
names=['exact-slot-sort','one-spill-sort','twin-bucket-sort','any-spacing-pair-sort','mean-width-pair-sort']
classes=B/'classes';classes.mkdir(exist_ok=True)
run([JAVAC,'--release','17','-d',classes,*[ROOT/'sorting'/s/'java'/(''.join(p.title() for p in s.split('-'))+'.java') for s in names],D/'src/JavaPorts.java'])
args=[]
for name in names:
    module=name.replace('-','_');lib=B/f'lib{module}.rlib'
    run([RUSTC,'--edition=2021','-C','opt-level=3','--crate-type=lib','--crate-name',module,ROOT/'sorting'/name/'rust/src/lib.rs','-o',lib])
    args+=['--extern',f'{module}={lib}']
run([RUSTC,'--edition=2021','-C','opt-level=3',D/'src/rust_ports.rs',*args,'-o',B/'rust'])
with tempfile.TemporaryDirectory() as temp:
    project=Path(temp);shutil.copyfile(D/'src/go_ports.go',project/'main.go')
    go_mod='module example/pbbscheck\n\ngo 1.22\n'
    for s in names:
        path='github.com/xdlbx/algorithms/sorting/'+s+'/go'
        go_mod+=f'require {path} v0.0.0\nreplace {path} => "{ROOT/"sorting"/s/"go"}"\n'
    (project/'go.mod').write_text(go_mod)
    run([GO,'build','-mod=readonly','-o',B/'go','.'],cwd=project,env=dict(os.environ,GOPROXY='off',GOSUMDB='off',GOTOOLCHAIN='local',GOWORK='off'))

mean=ROOT/'sorting/mean-width-pair-sort'
run([os.environ.get('SWIFTC','swiftc'),'-O','-whole-module-optimization',
     mean/'swift/Sources/MeanWidthPairSort/MeanWidthPairSort.swift',
     mean/'python/benchmarks/language-expansion/swift/Controls.swift',D/'src/main.swift','-o',B/'swift'])
