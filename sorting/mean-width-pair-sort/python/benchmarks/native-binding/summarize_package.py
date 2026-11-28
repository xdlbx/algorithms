"""Rebuild the same-input comparison for the checked public 0.1.0 bindings."""
import csv
from collections import defaultdict
from pathlib import Path

from summarize import DISPLAY, FAMILIES, LABEL, LANGUAGES, load_csv, ns, paired

HERE = Path(__file__).resolve().parent

def main():
    manifest={(r["family"],r["n"],r["rep"]):r["sha256"] for r in load_csv(HERE/"fixture-manifest.csv")}
    results=[]
    text=["# Native package performance", "These timings use the public ABI-1 loader in each language. Each row measures a whole ordinary list or Array call with private encoding, checked uint64 conversion and in-place writeback. The five paired observations include the same builtins, third-party libraries, diagnostic bridge and pure port on identical input. Times are medians in nanoseconds per key. Ratios are median paired control time divided by public native time."]
    for lang in LANGUAGES:
        groups=defaultdict(lambda:defaultdict(dict))
        raw=load_csv(HERE/f"package-{lang}.csv")
        assert len(raw)==(450 if lang=="python" else 350)
        for r in raw:
            assert r["language"]==lang and r["contract"]=="object" and r["verified"]=="yes"
            assert r["sha256"]==manifest[r["family"],r["n"],r["rep"]]
            reps=groups[int(r["n"]),r["family"]][r["method"]]
            assert int(r["rep"]) not in reps and int(r["elapsed_ns"])>0
            reps[int(r["rep"])]=r
        text+=[f"## {lang.title()}",
               "| Input | Keys | Public ns/key | Fastest library | Library / public | Pure / public | Diagnostic / public |\n|---|---:|---:|---|---:|---:|---:|"]
        for n in (65536,262144):
            for fam in FAMILIES:
                methods=groups[n,fam]
                assert all(set(v)=={1,2,3,4,5} for v in methods.values())
                cand=methods["public-native"]
                for i in cand:
                    assert cand[i]["route"]==methods["pure-port"][i]["route"]==methods["ffi-mean-width"][i]["route"]
                best=min([m for m in methods if m in LABEL],key=lambda m:(ns(methods[m]),m))
                lib=paired(methods[best],cand); pure=paired(methods["pure-port"],cand)
                diagnostic=paired(methods["ffi-mean-width"],cand)
                results.append(dict(language=lang,family=fam,n=n,route=cand[1]["route"],native_ns_per_key=ns(cand)/n,
                      best_library=best,library_ns_per_key=ns(methods[best])/n,paired_library_over_public=lib,
                      pure_ns_per_key=ns(methods["pure-port"])/n,paired_pure_over_public=pure,
                      ffi_diagnostic_ns_per_key=ns(methods["ffi-mean-width"])/n,paired_diagnostic_over_public=diagnostic,
                      paired_std_bridge_over_public=paired(methods["ffi-std-sort"],cand)))
                text[-1] += f"\n| {DISPLAY[fam]} | {n:,} | {ns(cand)/n:.2f} | {LABEL[best]} | {lib:.2f}× | {pure:.2f}× | {diagnostic:.2f}× |"
    with (HERE/"package-summary.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=results[0].keys(),lineterminator="\n");w.writeheader();w.writerows(results)
    text+=["The standard-library Python loader uses array('Q') and ctypes. Ruby validates Integer types and the unsigned bounds before packing. The diagnostic instead uses NumPy conversion in Python and accepts prevalidated Ruby fixture keys. All reported benchmarks used the same little-endian arm64 host. Detailed fixture methods and reproduction instructions are in the [study description](README.md).",
           "[Exact values](package-summary.csv) · [Python observations](package-python.csv) · [Ruby observations](package-ruby.csv)"]
    (HERE/"package-results.md").write_text("\n\n".join(text)+"\n")
if __name__=="__main__":
    main()
