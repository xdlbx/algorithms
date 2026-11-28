"""Generate a minimal, checkable distance adaptation beside the original pinned GAPBS BFS."""
from pathlib import Path
import argparse
import hashlib

PIN='941462c7c42e786e4e006a9211b0576ef78d23f7'

def prepare(upstream,out):
    source=(upstream/'src/bfs.cc').read_text()
    block=source[source.index('int64_t BUStep('):source.index('void PrintBFSStats')]
    # Helper functions for bitmap/queue conversions and initialization are unchanged
    # and shared with the original translation unit included by worker.cpp.
    funcs=block[:block.index('void QueueToBitmap')]+block[block.index('pvector<NodeID> DOBFS('):]
    changes=[
        ('int64_t BUStep(', 'int64_t DistanceBUStep('),
        ('Bitmap &next) {','Bitmap &next, NodeID level) {'),
        ('parent[u] = v;', 'parent[u] = level;'),
        ('int64_t TDStep(', 'int64_t DistanceTDStep('),
        ('SlidingQueue<NodeID> &queue) {','SlidingQueue<NodeID> &queue, NodeID level) {'),
        ('compare_and_swap(parent[v], curr_val, u)','compare_and_swap(parent[v], curr_val, level)'),
        ('pvector<NodeID> DOBFS(', 'pvector<NodeID> DistanceDOBFS('),
        ('parent[source] = source;', 'parent[source] = 0;\n  NodeID level = 0;'),
        ('BUStep(g, parent, front, curr)', 'DistanceBUStep(g, parent, front, curr, ++level)'),
        ('TDStep(g, parent, queue)', 'DistanceTDStep(g, parent, queue, ++level)')]
    for old,new in changes:
        if funcs.count(old)!=1: raise ValueError('upstream source drift at '+old)
        funcs=funcs.replace(old,new)
    out.write_text('// Generated from GAPBS '+PIN+' bfs.cc. See its upstream license.\n'+funcs)
    print('adaptation SHA-256',hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('upstream',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();prepare(a.upstream,a.output)
