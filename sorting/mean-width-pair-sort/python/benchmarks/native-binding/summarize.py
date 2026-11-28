"""Validate paired measurements and report nanoseconds per key and paired baseline/candidate ratios."""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
LANGUAGES = ("python","ruby")
FAMILIES = ("trace_seconds","trace_voltage","stride_three","uniform64","skewed_outliers")
DISPLAY = { "trace_seconds":"Meter seconds", "trace_voltage":"Meter voltage", "stride_three":"Stride three",
            "uniform64":"Uniform uint64", "skewed_outliers":"Skew + outliers"}
LABEL = { "numpy-quicksort":"NumPy quick", "numpy-heapsort":"NumPy heap", "numpy-stable":"NumPy stable",
          "numpy-histogram":"NumPy histogram / stable", "list-sort":"list.sort", "array-sort":"Array#sort!",
          "numo-sort":"Numo sort", "ruby-tally":"Ruby tally" }
def load_csv(path):
    with path.open() as f:
        return list(csv.DictReader(f))
def paired(ctrl, cand):
    assert ctrl.keys()==cand.keys()
    return median(int(ctrl[i]["elapsed_ns"])/int(cand[i]["elapsed_ns"]) for i in cand)
def ns(samples, column="elapsed_ns"):
    return median(int(s[column]) for s in samples.values())
def main():
    manifest=load_csv(HERE/"fixture-manifest.csv")
    assert len(manifest)==60
    identities={(r["family"],int(r["n"]),int(r["rep"])):r["sha256"] for r in manifest}
    assert len(identities)==60
    groups=defaultdict(lambda:defaultdict(dict))
    for lang in LANGUAGES:
        rows=load_csv(HERE/(lang+".csv"))
        assert len(rows)==(700 if lang=="python" else 500)
        for row in rows:
            family=row["family"]; n=int(row["n"]); rep=int(row["rep"])
            assert row["language"]==lang and row["verified"]=="yes" and rep in range(1,6)
            assert row["sha256"]==identities[family,n,rep] and int(row["elapsed_ns"])>0
            if row["method"].startswith("ffi-"):
                assert 0<int(row["abi_ns"])<=int(row["elapsed_ns"])
            reps=groups[lang,row["contract"],family,n][row["method"]]
            assert rep not in reps
            reps[rep]=row
    out=[]
    text=["# Paired binding measurements",
          "Each row summarizes five measured permutations. Time is the median in nanoseconds per key. The library column names the quickest measured library control for the same input and output container. Ratios are medians of per-input control time divided by FFI Mean-Width time. Above one favors Mean-Width. The standard-sort column uses C++ std::sort through the same ABI.",
          "Outside ABI is the median share of each candidate’s end-to-end elapsed time spent outside its timed FFI invocation. In ordinary containers it includes both conversions, in-place replacement and wrapper overhead. The ABI interval includes copies into and out of the C++ vector. Both measurements include timer overhead."]
    for lang,contract in (("python","object"),("python","ndarray"),("ruby","object"),("ruby","bytes")):
        title = {"object":"ordinary list" if lang=="python" else "ordinary Array",
                 "ndarray":"prebuilt uint64 ndarray", "bytes":"prepacked mutable bytes"}[contract]
        text.extend([f"## {lang.title()} · {title}",
                     "| Input | Keys | FFI ns/key | Best library | Library / FFI | C++ std / FFI | Pure / FFI | Outside ABI |\n|---|---:|---:|---|---:|---:|---:|---:|"])
        for n in (65536,262144):
            for family in FAMILIES:
                methods=groups[lang,contract,family,n]
                assert all(set(vals)==set(range(1,6)) for vals in methods.values())
                candidate=methods["ffi-mean-width"]
                controls=[m for m in methods if m in LABEL]
                best=min(controls,key=lambda m:(ns(methods[m]),m))
                lib_ratio=paired(methods[best],candidate)
                std_ratio=paired(methods["ffi-std-sort"],candidate)
                outside=median(1-int(s["abi_ns"])/int(s["elapsed_ns"]) for s in candidate.values())
                pure_ratio=paired(methods["pure-port"],candidate) if contract=="object" else None
                routes=",".join(sorted({r["route"] for r in candidate.values()}))
                data=dict(language=lang,contract=contract,family=family,n=n,route=routes,
                          ffi_ns_per_key=ns(candidate)/n,ffi_abi_ns_per_key=ns(candidate,"abi_ns")/n,
                          median_outside_fraction=outside,best_library=best,best_library_ns_per_key=ns(methods[best])/n,
                          paired_library_over_ffi=lib_ratio,ffi_std_ns_per_key=ns(methods["ffi-std-sort"])/n,
                          paired_std_over_ffi=std_ratio,paired_pure_over_ffi=pure_ratio,
                          pure_ns_per_key=ns(methods["pure-port"])/n if pure_ratio else "",
                          distinct_numo_contract_ns_per_key=ns(groups["ruby","numo",family,n]["numo-sort"])/n if lang=="ruby" and contract=="bytes" else "")
                out.append(data)
                pure_label=f"{pure_ratio:.2f}×" if pure_ratio else "—"
                text[-1]+=f"\n| {DISPLAY[family]} | {n:,} | {ns(candidate)/n:.2f} | {LABEL[best]} | {lib_ratio:.2f}× | {std_ratio:.2f}× | {pure_label} | {outside:.1%} |"
    text+=["The Ruby byte-string comparison charges Numo for importing and exporting the binary storage. Its own prebuilt NArray measurements are listed separately in the CSV. The raw files provide every control, route, method order and fixture hash.",
           "[Numeric summary](summary.csv) · [Python observations](python.csv) · [Ruby observations](ruby.csv)"]
    with (HERE/"summary.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=out[0].keys(),lineterminator="\n");w.writeheader();w.writerows(out)
    (HERE/"results.md").write_text("\n\n".join(text)+"\n")
if __name__=="__main__":
    main()
