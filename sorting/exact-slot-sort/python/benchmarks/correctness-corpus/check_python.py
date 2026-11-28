"""Check all Python entry points on full binary input and expected vectors."""
from array import array
from pathlib import Path
import struct
import sys

from generate import MAGIC, ROUTES


def vector(f,n):
    data=array("Q")
    data.fromfile(f,n)
    if sys.byteorder=="big":data.byteswap()
    return data.tolist()


def main(repo,corpus,native):
    sys.path[:0]=[str(repo/"sorting/exact-slot-sort/python/benchmarks"),str(repo/"sorting/mean-width-pair-sort/python")]
    from support import SLUGS,load
    from mean_width_pair_sort_native import NativeMeanWidthPairSort
    sorters=[load(k) for k in SLUGS]+[NativeMeanWidthPairSort.load(native).sort_in_place]
    with corpus.open("rb") as f:
        assert f.read(8)==MAGIC
        case=0
        while entry:=f.read(9):
            n,*routes=struct.unpack("<I5B",entry)
            keys=vector(f,n);expected=vector(f,n)
            results=[]
            for j,sort in enumerate(sorters):
                copied=keys.copy()
                route=sort(copied)
                if copied!=expected or route!=ROUTES[routes[min(j,4)]]:
                    raise ValueError((case,j,n,route))
                results.append(route)
            print(case,*results,sep=",");case+=1

if __name__=="__main__":
    main(*(Path(s) for s in sys.argv[1:]))
