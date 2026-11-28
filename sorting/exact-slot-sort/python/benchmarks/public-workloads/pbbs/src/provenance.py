"""Hash consumed project code and named upstream entry points; the complete upstream trees are Git-pinned."""
import csv
from hashlib import sha256
import os
from pathlib import Path
D=Path(__file__).resolve().parents[1];root=Path(os.environ['ALGORITHMS_ROOT'])
def main():
    files=[]
    for leaf in sorted((root/'sorting').glob('*-sort')):
        slug=leaf.name;mod=slug.replace('-','_');cls=''.join(p.title() for p in slug.split('-'))
        files.extend(('algorithms',root,k) for k in [
            *leaf.glob('cpp/*.hpp'), leaf/'java'/(cls+'.java'),leaf/'rust/src/lib.rs',leaf/'ruby/lib'/(mod+'.rb'),
            leaf/'python'/(mod+'.py'),*filter(lambda p:not p.name.endswith('_test.go'),(leaf/'go').glob('*.go')),leaf/'go/go.mod'])
    for name in ['sorting/mean-width-pair-sort/python/mean_width_pair_sort_native.py',
                 'sorting/mean-width-pair-sort/ruby/lib/mean_width_pair_sort/native.rb',
                 'sorting/mean-width-pair-sort/cpp/native/mean_width_pair_sort.cpp',
                 'sorting/mean-width-pair-sort/cpp/native/mean_width_pair_sort.h',
                 'sorting/mean-width-pair-sort/javascript/index.mjs','sorting/mean-width-pair-sort/javascript/number-lane-sort.mjs',
                 'sorting/mean-width-pair-sort/javascript/mean-width-pair-sort.mjs',
                 'sorting/mean-width-pair-sort/swift/Sources/MeanWidthPairSort/MeanWidthPairSort.swift',
                 'sorting/mean-width-pair-sort/python/benchmarks/language-expansion/swift/Controls.swift',
                 'sorting/mean-width-pair-sort/python/benchmarks/language-expansion/javascript/controls.mjs',
                 'sorting/exact-slot-sort/cpp/benchmarks/baselines.hpp','sorting/exact-slot-sort/python/benchmarks/support.py',
                 'sorting/exact-slot-sort/python/benchmarks/benchmark.py','sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py']:
        files.append(('algorithms',root,root/name))
    up=D/'upstream'
    for pattern in ['LICENSE','testData/sequenceData/randomSeq.C','testData/sequenceData/exptSeq.C','testData/sequenceData/sequenceData.h','benchmarks/integerSort/bench/isort*','benchmarks/integerSort/bench/testInputs_small','benchmarks/integerSort/*RadixSort/isort.h','docs/benchmarks/integerSort.md']:
        files.extend(('PBBS',up,p) for p in up.glob(pattern))
    files.extend(('ParlayLib',up/'parlaylib',p) for p in [up/'parlaylib/LICENSE',up/'parlaylib/include/parlay/primitives.h'])
    with (D/'results/source-files.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(('project','source_path','sha256'))
        for project,base,p in sorted(files,key=lambda x:(x[0],str(x[2]))):
            w.writerow((project,p.relative_to(base).as_posix(),sha256(p.read_bytes()).hexdigest()))
if __name__=='__main__':main()
