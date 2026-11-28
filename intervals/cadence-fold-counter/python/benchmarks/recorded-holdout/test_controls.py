from itertools import combinations_with_replacement
from random import Random
from cadence_controls import METHODS

def oracle(xs,w,c):
    cuts=sorted({0,w}|{v%w+1 for v in xs})
    def valid(p):
        buckets={}
        for v in xs:
            b=(v-p)//w
            buckets[b]=buckets.get(b,0)+1
        return max(buckets.values(),default=0)<=c
    return sum(b-a for a,b in zip(cuts,cuts[1:]) if valid(a))

def check(xs,w,c):
    want=oracle(xs,w,c)
    names=METHODS if w<=4096 else METHODS.keys()-{'dense-difference','bitset','direct'}
    for k in names:
        got=METHODS[k](xs,w,c)
        assert got==want,(k,xs,w,c,got,want)
if __name__=='__main__':
    nchecks=0
    for n in range(6):
        for xs in combinations_with_replacement(range(5),n):
            for w in range(1,8):
                for c in range(1,4):
                    check(xs,w,c);nchecks+=1
    rng=Random(20261127)
    for i in range(500):
        xs=sorted(rng.choice([0,1,2**63,2**64-1,rng.randrange(2**64)]) for _ in range(rng.randrange(15)))
        check(xs,rng.choice([4097,65537,2**63+1,2**64-1]),rng.randrange(1,7));nchecks+=1
    print(f'{nchecks} occupancy-oracle cases passed for eligible controls')
