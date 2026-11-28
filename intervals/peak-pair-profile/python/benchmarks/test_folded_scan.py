"""Differential tests of both chronological-fold implementations (Python 3 and Ruby)."""
from collections import Counter
from itertools import combinations_with_replacement
import json
from pathlib import Path
import random
import subprocess
import sys
from folded_scan import folded_scan

def oracle(xs,w):
    cuts=sorted({0,w}|{x%w+1 for x in xs})
    freq=Counter()
    for a,b in zip(cuts,cuts[1:]):
        counts=Counter((x-a)//w for x in xs)
        freq[max(counts.values(),default=0)]+=b-a
    return sorted(freq.items())

def main(ruby):
    cases=[(xs,w) for n in range(7) for xs in combinations_with_replacement(range(7),n)
           for w in range(1,12)]
    rng=random.Random(91724312)
    for _ in range(2000):
        w=rng.choice([65537,(1<<63)+1,(1<<64)-1,rng.randrange(1,1<<64)])
        choices=[0,1,w-1,w,(1<<63)-1,(1<<64)-1,rng.randrange(1<<64)]
        cases.append((sorted(rng.choice(choices) for _ in range(rng.randrange(35))),w))
    script="""require 'json'; STDIN.each_line do |line|
  xs,w=JSON.parse(line); puts JSON.generate(FoldedScan.profile(xs,w)); end"""
    module=Path(__file__).resolve().parents[2]/'ruby/benchmarks/folded_scan.rb'
    answers=subprocess.run([ruby,'-r',str(module),'-e',script],
          input=''.join(json.dumps(r)+'\n' for r in cases),capture_output=True,text=True,check=True).stdout.splitlines()
    assert len(answers)==len(cases)
    for (xs,w),rb in zip(cases,answers):
        target=oracle(xs,w)
        assert folded_scan(xs,w)==target,(xs,w)
        assert [tuple(it) for it in json.loads(rb)]==target,(xs,w)
    print(f'{len(cases)} inputs and widths matched the critical-phase occupancy oracle in both languages')
if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else 'ruby')
