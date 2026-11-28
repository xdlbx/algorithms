import sys
from pathlib import Path
repo,build,manifest,output=map(Path,sys.argv[1:])
sys.path[:0]=[str(repo/'sorting/exact-slot-sort/python/benchmarks'),str(repo/'sorting/mean-width-pair-sort/python')]
import benchmark
from mean_width_pair_sort_native import NativeMeanWidthPairSort
original=benchmark.catalogue()
libs={p.stem:NativeMeanWidthPairSort.load(p) for p in sorted(build.glob('*.so'))}
benchmark.catalogue=lambda: original+[benchmark.Method(name,False,lib.sort_in_place) for name,lib in libs.items()]
sys.argv=[sys.argv[0],'--manifest',str(manifest),'--output',str(output)]
benchmark.main()
