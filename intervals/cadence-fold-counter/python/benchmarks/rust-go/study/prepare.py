"""Build the public Go and Rust candidates beside the existing eleven interval methods."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parents[1]
PORTS=next(p for p in HERE.parents if (p/'rust/src/lib.rs').is_file() and (p/'go/counter.go').is_file())
def patch(p,old,new):
    s=p.read_text()
    if s.count(old)!=1:raise RuntimeError(f'Changed study interface: {p}: {old}')
    p.write_text(s.replace(old,new))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository',type=Path)
    parser.add_argument('work',type=Path)
    args=parser.parse_args()
    repo=args.repository.resolve(); build=args.work.resolve()
    env=dict(os.environ,GOWORK='off',GOPROXY='off',CARGO_NET_OFFLINE='true',CARGO_TARGET_DIR=str(build/'target'),RUSTFLAGS='-C target-cpu=native')
    def run(xs,**kwargs):subprocess.run(xs,env=env,check=True,**kwargs)
    public=repo/'intervals/phase-window-counter/python/benchmarks/public-workloads'
    run([sys.executable,public/'run.py',build/'unused',build,build/'unused-results','--languages','rust','go','--compile-only'])
    # Copy the new candidate into the disposable study tree, keeping deps local.
    new=build/'intervals/cadence-fold-counter'
    shutil.copytree(PORTS/'go',new/'go',dirs_exist_ok=True)
    shutil.copytree(PORTS/'rust',new/'rust',ignore=shutil.ignore_patterns('target'),dirs_exist_ok=True)
    shutil.copyfile(HERE/'study/challenge.go',new/'go/challenge.go')
    with (new/'rust/src/lib.rs').open('a') as lib:lib.write('\n'+(HERE/'study/challenge.rs').read_text())
    anchor=build/'intervals/anchor-mask-counter'
    gs=anchor/'go/study'
    with (gs/'go.mod').open('a') as m:
        m.write('\nrequire github.com/xdlbx/algorithms/intervals/cadence-fold-counter/go v0.0.0\nreplace github.com/xdlbx/algorithms/intervals/cadence-fold-counter/go => ../../../cadence-fold-counter/go\n')
    shutil.copyfile(HERE/'study/controls.go',gs/'cadence.go')
    rs=anchor/'rust/benchmarks'
    with (rs/'Cargo.toml').open('a') as m:
        m.write('\ncadence-fold-counter = { path = "../../../cadence-fold-counter/rust" }\n')
    src=rs/'src/main.rs'
    patch(src,'mod projected;', 'mod projected;\nmod cadence;')
    patch(src,'match method {','''match method {
                "uniform-progression" => |x,w,c| cadence_fold_counter::progression(x,w,c,phase_window_counter::count),
                "drawdown-proof" => |x,w,c| cadence_fold_counter::drawdown(x,w,c,phase_window_counter::count),
                "record-peak" => cadence_fold_counter::count,
                "cadence-fold" => cadence_fold_counter::count_runs,
                "no-fold-union" => cadence_fold_counter::unfolded,
                "word-mask" => cadence_fold_counter::word,
                "paired-probe" => cadence::paired_probe,''')
    shutil.copyfile(HERE/'study/controls.rs',rs/'src/cadence.rs')
    run([os.getenv('GO','go'),'build','-o',build/'go-bench','.'],cwd=gs)
    run([os.getenv('CARGO','cargo'),'build','--release','--offline','--bin','anchor-mask-benchmark','--manifest-path',rs/'Cargo.toml'])
if __name__=='__main__':main()
