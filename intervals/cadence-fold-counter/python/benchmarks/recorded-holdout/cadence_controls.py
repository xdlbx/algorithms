"""Strong matched controls, including single-pass unfused masks and shortcuts."""
from pathlib import Path
import sys
import os
r=Path(os.environ.get('CADENCE_REPO', Path(__file__).resolve().parents[5]))
a=r/'intervals/anchor-mask-counter/python'
ph=r/'intervals/phase-window-counter/python'
legacy=ph/'benchmarks/public-workloads'
sys.path[:0]=list(map(str,(a/'benchmarks',a,ph,legacy/'controls',r/'intervals/cadence-fold-counter/python')))
if os.environ.get('CADENCE_EXTENSIONS'):
    sys.path.insert(0, os.environ['CADENCE_EXTENSIONS'])
from benchmark import METHODS as OLD
from early import count as early, separated, crowded
from phase_window_counter import count as phase
from cadence_fold_counter import count as fold, _sparse_count

def nofold(xs,w,c):
    if not 1 <= w < 1<<64 or c < 1: raise ValueError
    n=len(xs)
    if n<=c:return w
    if w>4096:
        return _sparse_count(((x,w-(y-x)) for x,y in zip(xs,xs[c:]) if y-x<w),w)
    full=(1<<w)-1
    forbidden=0
    for x,y in zip(xs,xs[c:]):
        d=w-(y-x)
        if d<=0:continue
        if d==w:return 0
        end=x%w+1
        start=end-d
        if start>=0:forbidden|=((1<<d)-1)<<start
        else:forbidden|=((1<<end)-1)|(full^((1<<(start+w))-1))
        if forbidden==full:return 0
    return w-forbidden.bit_count()

def runfold(xs,w,c):
    def runs():
        for r in range(min(c,len(xs)-c)):
            prev=origin=xs[r]
            deficit=0
            for i in range(r+c,len(xs),c):
                x=xs[i]
                d=w-(x-prev)
                if d>=0:
                    deficit+=d
                    if deficit>=w:
                        yield origin,w
                        return
                else:
                    if deficit:yield origin,deficit
                    origin=x
                    deficit=0
                prev=x
            if deficit: yield origin,deficit
    if w>4096:return _sparse_count(runs(),w)
    full=(1<<w)-1;bad=0
    for x,d in runs():
        if d==w:return 0
        e=x%w+1;s=e-d
        bad |= (((1<<d)-1)<<s) if s>=0 else ((1<<e)-1)|(full^((1<<(w+s))-1))
        if bad==full:return 0
    return w-bad.bit_count()

def envelope(xs,w,c):
    # An independent density witness from the min and max of the whole sample.
    n=len(xs)
    if n<=c:return w
    if xs[-1]-xs[0] <= ((n-1)//c-1)*w:return 0
    return nofold(xs,w,c)

def scalar_word(xs,w,c):
    # Keep surviving phases, using a duplicated cyclic mask to avoid a branch.
    if len(xs)<=c:return w
    if w>4096:return phase(xs,w,c)
    full=(1<<w)-1
    live=full
    for x,y in zip(xs,xs[c:]):
        gap=y-x
        if gap>=w:continue
        if not gap:return 0
        strip=((1<<gap)-1)<<(x%w+1)
        live &= strip | (strip>>w)
        if not live:return 0
    return live.bit_count()

METHODS={**OLD,'early-proof':early,'separated':separated,'crowded':crowded,'unfolded-word':nofold,'survivor-word':scalar_word,'span-guard':envelope,'run-fold':runfold,'excursion-fold':fold}

def drawdown(xs, w, c):
    for lane in range(min(c, len(xs)-c)):
        lag = 0
        for i in range(lane, len(xs)-c, c):
            lag = max(0, lag + w - (xs[i+c]-xs[i]))
            if lag >= w:
                return 0
    return phase(xs, w, c)


def progression(xs, w, c):
    n = len(xs)
    if n <= c:
        return w
    gap = xs[c]-xs[0]
    if not gap:
        return 0
    for i in range(c+1, n):
        if xs[i]-xs[i-c] != gap:
            return phase(xs, w, c)
    if gap >= w:
        return w
    def spans():
        for lane in range(min(c, n-c)):
            yield xs[lane], min(w, (n-1-lane)//c*(w-gap))
    return _sparse_count(spans(), w)

METHODS.update({'drawdown-probe':drawdown, 'progression-guard':progression})
