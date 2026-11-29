"""Count respondent unions for the fixed 2026 roster. Emit aggregate counts only."""
import argparse,csv,hashlib,json,re
from collections import Counter
from pathlib import Path
from urllib.request import urlopen
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parent
REV="9dd5c163b7ec09ce5503f711c37a99dbd80ff3c7"
URL=f"https://media.githubusercontent.com/media/StackExchange/Survey/{REV}/packages/archive/2026/survey_results_public.csv"
SHA="ad520b4d5d71f240141e63f0d6f81a3b1898cbdc69efe9ea985496533b15fc2c"
FIELDS=["LanguagesHaveWorkedWith","LanguagesWantToWorkWith","LanguagesUsedAI"]
# Keep the two historical source rosters fixed as the catalog gains later ports.
EXACT_BEFORE_CSHARP = {"C++", "Go", "Java", "Python", "Ruby", "Rust"}
CATALOG_BEFORE_CSHARP = EXACT_BEFORE_CSHARP | {"JavaScript", "Swift"}


def present(x):
    return x not in ("", "NA")


def analyze(path, catalog_root):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=SHA: raise ValueError("wrong public archive version")
    data=json.loads((ROOT/'stack-overflow-2026-usage.json').read_text())
    ranked=[r['response'] for r in data['data'] if r['response']!='Other']
    markup_query={'SQL','HTML/CSS'}
    labels = {'cpp':'C++','java':'Java','rust':'Rust','go':'Go','python':'Python','ruby':'Ruby','javascript':'JavaScript','swift':'Swift','csharp':'C#'}
    manifests = {p: json.loads(p.read_text()) for p in catalog_root.glob('*/*/python/paper/eligibility.json')}
    if not manifests:
        raise ValueError("missing catalog eligibility manifests")
    released = {labels[l] for m in manifests.values() for l in m['qualified']}
    source = {labels[l] for m in manifests.values() for l in m['entries']}
    groups={'catalog_released_languages':released,'catalog_source_languages':source}
    exact_path = catalog_root / "sorting/exact-slot-sort/python/paper/eligibility.json"
    if exact_path not in manifests:
        raise ValueError("missing Exact Slot Sort eligibility manifest")
    exact = manifests[exact_path]
    groups["exact_slot_sort_released_languages"] = {labels[l] for l in exact["qualified"]}
    groups["exact_slot_sort_source_languages"] = {labels[l] for l in exact["entries"]}
    historical = {"catalog": CATALOG_BEFORE_CSHARP, "exact_slot_sort": EXACT_BEFORE_CSHARP}
    new_csharp_users = Counter()
    for scope, earlier in historical.items():
        groups[f"{scope}_before_csharp"] = earlier
        groups[f"{scope}_with_csharp"] = earlier | {"C#"}
    for n in (20,25,30):
        ranked_n=ranked[:n]
        groups[f'top_{n}_named']=set(ranked_n)
        groups[f'top_{n}_remove_SQL_and_HTML_CSS']=set(ranked_n)-markup_query
        groups[f'top_{n}_refill_without_SQL_and_HTML_CSS']=set(x for x in [r for r in ranked if r not in markup_query][:n])
        groups[f'top_{n}_direct_library_targets']=set(ranked_n)-markup_query-{'Bash/Shell (all shells)','PowerShell','Assembly','Nix'}
    counts=Counter();all_rows=any_grid=used_rows=0
    separate_counts=Counter()
    with path.open(encoding='utf8',newline='') as file:
        for r in csv.DictReader(file):
            all_rows+=1
            if not any(present(r[k]) for k in FIELDS):continue
            any_grid+=1
            if not present(r[FIELDS[0]]):continue
            used_rows+=1
            used={l.strip() for l in r[FIELDS[0]].split(';')}
            separate_counts.update(used)
            if "C#" in used:
                new_csharp_users.update(scope for scope, earlier in historical.items() if earlier.isdisjoint(used))
            counts.update(name for name,choices in groups.items() if used & choices)
    assert (all_rows,any_grid,used_rows)==(30903,14099,13924)
    with (ROOT/'coverage.csv').open('w',newline='') as file:
        out=csv.writer(file, lineterminator='\n');out.writerow(['scope','named_choices','unique_users','any_language_grid_response','share_grid_percent','any_past_use_response','share_past_use_percent','all_valid_responses','share_all_valid_percent','languages'])
        for name,choices in groups.items():
            k=counts[name]
            out.writerow([name,len(choices),k,any_grid,f'{100*k/any_grid:.3f}',used_rows,f'{100*k/used_rows:.3f}',all_rows,f'{100*k/all_rows:.3f}','|'.join(x for x in ranked if x in choices)])
    guide = ROOT / "README.md"
    body = guide.read_text()
    current_rows = {
        "catalog_released_languages": "Released language somewhere in the catalog",
        "catalog_source_languages": "Source language somewhere in the catalog",
        "exact_slot_sort_released_languages": "Released language for Exact Slot Sort",
        "exact_slot_sort_source_languages": "Source language for Exact Slot Sort",
    }
    for group, label in current_rows.items():
        k = counts[group]
        line = f"| {label} ({len(groups[group])}) | {k:,} | {100*k/any_grid:.3f}% |"
        body, replacements = re.subn(rf"^\| {label} .*$", line, body, flags=re.M)
        if replacements != 1:
            raise ValueError(f"missing coverage row for {group}")
    for scope, label in [("catalog", "Entire catalog"), ("exact_slot_sort", "Exact Slot Sort")]:
        before = counts[f"{scope}_before_csharp"]
        after = counts[f"{scope}_with_csharp"]
        extra = new_csharp_users[scope]
        if before + extra != after:
            raise ValueError("C# marginal count disagrees with the two respondent unions")
        line = (f"| {label} | {len(historical[scope])} → {len(historical[scope])+1} | {before:,} | "
                f"{after:,} | {extra:,} | {separate_counts['C#'] - extra:,} |")
        body, replacements = re.subn(rf"^\| {label} \|.*$", line, body, flags=re.M)
        if replacements != 1:
            raise ValueError(f"missing historical coverage row for {scope}")
    guide.write_text(body)
    with (ROOT/'marginal-check.csv').open('w',newline='') as file:
        out=csv.writer(file);out.writerow(['published_label','site_count','export_raw_count','difference_export_minus_site'])
        for row in data['data']:
            label=row['response']; k=separate_counts['Other, please specify' if label=='Other' else label]
            out.writerow([label,row['count'],k,k-row['count']])
def main():
    ap=argparse.ArgumentParser();ap.add_argument('public_csv',nargs='?',type=Path)
    ap.add_argument('--catalog-root', type=Path, default=ROOT.parents[4],
                    help='checkout containing the catalog eligibility manifests')
    opts=ap.parse_args()
    if opts.public_csv: analyze(opts.public_csv, opts.catalog_root)
    else:
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'survey.csv'
            with urlopen(URL,timeout=180) as src,path.open('wb') as dest:
                while block:=src.read(1024*1024):dest.write(block)
            analyze(path, opts.catalog_root)
if __name__=='__main__':main()
