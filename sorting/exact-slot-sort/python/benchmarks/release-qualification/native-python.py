"""Add the two same-loader entries to the repository's unmodified Python driver."""
import sys
from pathlib import Path
repo, candidate, control, manifest, output = map(Path, sys.argv[1:])
sys.path[:0]=[str(repo/'sorting/exact-slot-sort/python/benchmarks'),str(repo/'sorting/mean-width-pair-sort/python')]
import benchmark
from mean_width_pair_sort_native import NativeMeanWidthPairSort

baseline = benchmark.catalogue()
public = NativeMeanWidthPairSort.load(candidate)
std = NativeMeanWidthPairSort.load(control)
benchmark.catalogue = lambda: baseline + [
    benchmark.Method('public-native',False, public.sort_in_place),
    benchmark.Method('same-loader-std-sort',False, std.sort_in_place)]
sys.argv=[sys.argv[0],'--manifest',str(manifest),'--output',str(output)]
benchmark.main()
