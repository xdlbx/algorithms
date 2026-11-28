"""Summarize paired per-month, per-language counts against the fastest other implementation."""

import argparse, csv, statistics
from collections import defaultdict
from pathlib import Path
from fixtures import HERE, METHODS, SETTINGS


def summarize(source, languages, pilot=False):
    methods = METHODS[:9] if pilot else METHODS
    output = []
    detailed = []
    for lang in languages:
        per = {}
        for panel in ("discovery", "confirmation"):
            rows = defaultdict(dict)
            with (source / f"{lang}-{panel}.csv").open() as f:
                for r in csv.DictReader(f):
                    if int(r["rep"]) == 0:
                        continue
                    key = r["family"], int(r["rep"])
                    name = r["method"]
                    if name in rows[key]:
                        raise ValueError(key)
                    time = int(r["elapsed_ns"]) / int(r["calls"])
                    is_resolved = time >= 1000 or (
                        int(r["calls"]) >= 16 and int(r["elapsed_ns"]) >= 20000
                    )
                    rows[key][name] = time, is_resolved, int(r["result"])
            if len(rows) != 48:
                raise ValueError("missing cells")
            for src, params in SETTINGS.items():
                for w, c in params:
                    family = f"{src}_{w}_{c}"
                    vals = [rows[family, rep] for rep in range(1, 7)]
                    if not all(
                        set(v) == set(methods) and len({r[2] for r in v.values()}) == 1
                        for v in vals
                    ):
                        raise ValueError(family)
                    for method, alg in [
                        ("phase-window", "phase-window-counter"),
                        ("anchor-mask", "anchor-mask-counter"),
                    ]:
                        triples = []
                        for rep, v in enumerate(vals, 1):
                            rival = min(
                                (m for m in v if m != method), key=lambda m: v[m][0]
                            )
                            a, ok, res = v[method]
                            b, other_ok, _ = v[rival]
                            triples.append((a / b, a < b, ok and other_ok, a, b))
                            detailed.append(
                                [
                                    lang,
                                    alg,
                                    src,
                                    256,
                                    w,
                                    c,
                                    panel,
                                    rep,
                                    method,
                                    rival,
                                    a,
                                    b,
                                    a / b,
                                    int(a < b),
                                    int(ok and other_ok),
                                    res,
                                ]
                            )
                        fastest = min(
                            (m for m in methods if m != method),
                            key=lambda m: statistics.median(v[m][0] for v in vals),
                        )
                        per[alg, src, w, c, panel] = [
                            statistics.median(t[0] for t in triples),
                            sum(t[1] for t in triples),
                            fastest,
                            min(min(t[-2:]) for t in triples),
                            all(t[2] for t in triples),
                        ]
        for alg, src, w, c, panel in per:
            if panel != "discovery":
                continue
            d = per[alg, src, w, c, "discovery"]
            h = per[alg, src, w, c, "confirmation"]
            ok = d[4] and h[4]
            passed = ok and max(d[0], h[0]) <= 0.9 and min(d[1], h[1]) == 6
            output.append(
                [
                    lang,
                    alg,
                    src,
                    256,
                    w,
                    c,
                    d[0],
                    d[1],
                    h[0],
                    h[1],
                    d[2],
                    h[2],
                    d[3],
                    h[3],
                    int(ok),
                    int(passed),
                ]
            )
    for file, header, data in [
        (
            "summary.csv",
            "language,algorithm,source,n,w,c,discovery_fraction,discovery_wins,confirmation_fraction,confirmation_wins,discovery_fastest,confirmation_fastest,discovery_min_ns,confirmation_min_ns,timing_resolved,external_pass",
            output,
        ),
        (
            "paired.csv",
            "language,algorithm,source,n,w,c,panel,rep,method,fastest_other,candidate_ns,fastest_other_ns,candidate_over_fastest,won,timing_resolved,result",
            detailed,
        ),
    ]:
        with (source / file).open("w", newline="") as f:
            out = csv.writer(f, lineterminator="\n")
            out.writerow(header.split(","))
            out.writerows(data)
    return output


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("results", type=Path)
    p.add_argument("--pilot", action="store_true")
    p.add_argument(
        "--languages", nargs="+", default=["python", "java", "rust", "ruby", "go"]
    )
    a = p.parse_args()
    out = summarize(a.results, a.languages, a.pilot)
    print("Gate", sum(r[-1] for r in out), "of", len(out))
