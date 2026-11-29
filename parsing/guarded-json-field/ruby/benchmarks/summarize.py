"""Recompute the frozen paired-round gate and summaries from raw worker CSV files."""
import argparse
import collections
import csv
import json
import statistics
from fractions import Fraction
from pathlib import Path

METHODS = {"guarded", "plain", "simdjson", "rapidjson", "sparser", "raw_union", "walker", "ruby_json"}
GROUPS, ROUNDS = 8, 9
SEEDS = {71821, 71822}

def read_worker(path, oracle, methods, seeds, candidate, resolution_gate=False):
    cells = collections.defaultdict(dict)
    meta = set()
    resolutions = set()
    with path.open() as f:
        for row in csv.DictReader(f):
            group, rnd, rank, ns = (int(row[k]) for k in ("group","round","position","wall_ns"))
            if group not in range(GROUPS) or rnd not in range(ROUNDS) or ns <= 0:
                raise ValueError(f"bad cell in {path}")
            if int(row["count"]) != oracle[group]["count"] or row["method"] in cells[group,rnd]:
                raise ValueError(f"wrong count or duplicate in {path}")
            if row["yjit"] not in {"true", "false"}:
                raise ValueError(f"invalid runtime mode in {path}")
            if resolution_gate:
                resolutions.add(int(row["clock_ns"]))
            meta.add((row["ruby"],row["yjit"],int(row["seed"])))
            cells[group,rnd][row["method"]] = rank, ns
    if len(cells) != GROUPS*ROUNDS or len(meta) != 1:
        raise ValueError(f"incomplete or mixed worker {path}")
    ruby, yjit, seed = meta.pop()
    if seed not in seeds:
        raise ValueError("unexpected worker seed")
    if resolution_gate and (len(resolutions) != 1 or min(resolutions) <= 0):
        raise ValueError(f"invalid clock resolution in {path}")
    q = next(iter(resolutions), 0)
    groups = collections.defaultdict(list)
    conservative = collections.defaultdict(list)
    winners = collections.Counter()
    elapsed = collections.defaultdict(list)
    for (g,_), cell in cells.items():
        if set(cell) != methods or sorted(pair[0] for pair in cell.values()) != list(range(len(methods))):
            raise ValueError(f"incomplete methods or positions in {path}")
        best = min(methods - {candidate}, key=lambda k:(cell[k][1],k))
        groups[g].append(cell[candidate][1] / cell[best][1])
        if resolution_gate:
            fastest = cell[best][1]
            # Infinity marks an unresolved lower bound on the comparator duration.
            conservative[g].append(Fraction(cell[candidate][1] + q, fastest - q)
                                   if fastest > q else float("inf"))
        winners[best] += 1
        for k,(_,ns) in cell.items(): elapsed[k].append(ns)
    group_medians = [statistics.median(groups[i]) for i in range(GROUPS)]
    ratio = statistics.median(v for vs in groups.values() for v in vs)
    result = dict(ruby=ruby, yjit=yjit=="true", seed=seed, group_medians=group_medians,
                median_ratio=ratio, pass_gate=ratio<=0.9 and max(group_medians)<1,
                fastest_controls=dict(winners), median_ns={k:statistics.median(v) for k,v in sorted(elapsed.items())})

    if resolution_gate:
        upper_groups = [statistics.median(conservative[i]) for i in range(GROUPS)]
        upper_median = statistics.median(v for vs in conservative.values() for v in vs)
        def display(x):
            return None if x == float("inf") else float(x)
        result.update(clock_ns=q,
                      conservative_group_medians=[display(x) for x in upper_groups],
                      conservative_median=display(upper_median),
                      pass_gate=upper_median < 1 and all(x < 1 for x in upper_groups))
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("oracle",type=Path)
    p.add_argument("workers",type=Path,nargs="+")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--refinement", action="store_true")
    mode.add_argument("--replication", action="store_true")
    mode.add_argument("--dual-width", action="store_true")
    args=p.parse_args()
    methods = METHODS | {"guarded_neon","plain_neon","walker_neon"} if args.refinement else METHODS
    seeds = {92821,92822} if args.refinement else SEEDS
    candidate = "guarded_neon" if args.refinement else "guarded"
    with args.oracle.open() as f:
        oracle=json.load(f)
    if args.replication:
        seeds = {"march": {310047, 310049}, "october": {1015047, 1015049}}[oracle["phase"]]
        candidate = "guarded_neon"
        methods = METHODS | {candidate, "plain_neon", "walker_neon", "nosj_memchr", "nosj_neon"}
    if args.dual_width:
        seeds = {"march": {44031, 44033}, "october": {44101, 44103}}[oracle["phase"]]
        candidate = "dual_packed"
        methods = {candidate, "dual_plain", "guarded_neon", "plain_neon", "walker_neon"}
    workers=[read_worker(path, oracle["groups"], methods, seeds, candidate, args.replication or args.dual_width)
             for path in args.workers]
    keys={(w["yjit"],w["seed"]) for w in workers}
    if len(keys)!=len(workers) or keys!={(m,s) for m in {w["yjit"] for w in workers} for s in seeds}:
        raise ValueError("need each independent worker exactly once per included mode")
    print(json.dumps(dict(phase=oracle["phase"],workers=workers),indent=2))
if __name__=="__main__":
    main()
