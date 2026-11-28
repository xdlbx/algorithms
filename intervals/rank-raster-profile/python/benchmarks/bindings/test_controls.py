"""Small synthetic cross-check; no recorded trajectories."""
from array import array
from collections import Counter
from itertools import combinations_with_replacement
from pathlib import Path
from random import Random
import sys
from controls import methods

def oracle(xs,w):
    cuts=sorted({0,w}|{v%w+1 for v in xs})
    hist=Counter()
    for a,b in zip(cuts,cuts[1:]):
        hist[max(Counter((x-a)//w for x in xs).values(),default=0)]+=b-a
    return sorted(hist.items())
def main(lib):
    panel=methods(lib,True,True)
    cases=[(xs,w) for n in range(6) for xs in combinations_with_replacement(range(5),n) for w in (1,2,5,8)]
    rng=Random(882002)
    for _ in range(600):
        base=rng.choice([0,2**63,2**64-1001])
        xs=sorted(base+rng.randrange(1000) for _ in range(rng.randrange(40)))
        cases.append((xs,rng.choice([1,63,64,65,65537,2**64-1])))
    for xs,w in cases:
        expected=oracle(xs,w)
        for rep in (list(xs),array('Q',xs)):
            for name,fn in panel.items():
                got=fn(rep,w)
                if got!=expected: raise AssertionError((name,xs,w,got,expected))
    print(f'{len(cases)} synthetic queries, both representations, {len(panel)} methods passed')
if __name__=='__main__':main(str(Path(sys.argv[1]).resolve()))
