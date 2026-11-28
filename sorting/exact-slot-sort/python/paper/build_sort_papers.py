"""Rebuild the five independent sorting reports and source tables. Python + ReportLab."""
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import median
from xml.sax.saxutils import escape
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

ROOT=Path(__file__).resolve().parents[4]
from paper_style import LANGUAGE_ORDER as LANGS, DISPLAY, TEAL, INK, MUTED, LIGHT, ORANGE
from paper_style import text, right, para, section, rule, header, footer, source, comparison_plot
SCENARIOS={'aligned_jitter':'Aligned jitter','half_shift':'Half-cell translation','nondyadic_jitter':'Jitter, spacing 7,501','nondyadic_triple':'Forced triple, spacing 5','one_late':'One late collision','two_late':'Two late collisions','many_pairs':'Many disjoint pairs','one_triple':'One triple','uniform64':'Uniform uint64','low_cardinality':'Low cardinality','sorted':'Already sorted','reverse':'Reverse order','nearly_sorted':'1% adjacent swaps','dense':'Dense distinct','stride_three':'Stride three','skewed_outliers':'Skew + extreme outliers','trace_minutes':'Meter clock, minutes','trace_seconds':'Meter clock, seconds','trace_voltage':'Measured voltage'}
STUDIES=[json.loads(p.read_text()) for p in sorted((ROOT/'sorting').glob('*/python/paper/study.json'))]
CANDIDATES={s['slug'] for s in STUDIES}
SETUPS={
'cpp':'Apple Clang 17.0.0, C++20, -O3 and native CPU tuning. The panel includes libc++ std::sort and prescan, TimSort, Ska Sort, VQSort, byte LSD radix, raw and compressed counting, and a matched histogram bucket sort.',
'java':'Amazon Corretto 25, primitive long arrays encoding uint64. Baselines include JDK sequential and parallel sort with timed sign normalization, a signed sort plus rotation, fastutil primitive radix, byte LSD, compressed counting and matched buckets. The parallel JDK baseline uses the common pool.',
'rust':'rustc 1.95.0, release profile and native tuning, operating on u64 slices. Competitors are standard stable and unstable sorts, radsort 0.1.1, compressed counting and a matched bucket sorter.',
'python':'CPython 3.12.13; NumPy 2.5.5. Ordinary-list comparators include list.sort and four NumPy list round trips: quick, heap, stable and bounded histogram. The latter four also ran with ndarray inputs and outputs in a separately labeled panel.',
'ruby':'CRuby 4.0.6 without YJIT; Numo NArray Alternative 0.12.0. Ordinary-Array competitors include Array#sort!, a sortedness prescan, tally-based sorting, and a Numo round trip. A separate Numo run starts and ends with its typed array.'}
ABBR={'compressed-counting':'Compressed count','counting':'Counting','matched-bucket':'Matched bucket','lsd-radix':'Byte radix','byte-lsd-radix':'Byte radix','timsort':'TimSort','ska-radix':'Ska Sort','vqsort':'VQSort','std-sort':'std::sort','prescan-std':'Prescan + STL','std-stable':'Rust stable','std-unstable':'Rust unstable','radsort-0.1.1':'radsort','jdk-sort-rotate':'JDK + rotate','jdk-arrays-sort':'JDK sequential','jdk-arrays-parallel-sort':'JDK parallel','fastutil-radix':'fastutil radix','python-list-sort':'list.sort','ruby-array-sort':'Array#sort!','ruby-prescan-array-sort':'Array prescan','ruby-tally-sort':'Ruby tally','numo-uint64-array-roundtrip':'Numo round trip','numo-uint64-narray-native':'Numo typed'}
for k,l in [('heapsort','heap'),('quicksort','quick'),('stable','stable'),('bounded-histogram-or-stable','histogram')]:
    ABBR['numpy-'+k+'-list-roundtrip']='NumPy '+l
    ABBR['numpy-'+k+'-ndarray-native']='Typed '+l
LINKS=[
 ('Isaac and Singleton (1956). Sorting by Address Calculation.','https://doi.org/10.1145/320831.320834'),
 ('Toussaint. Bucket Sorting in O(n) Expected Time.','https://cgm.cs.mcgill.ca/~godfried/publications/bucket.sort.pdf'),
 ('Kristo et al. (2020). The Case for a Learned Sorting Algorithm.','https://doi.org/10.1145/3318464.3389752'),
 ('Ferragina and Odorisio (2025). Fast, Robust, and Learned Distribution-Based Sorting.','https://doi.org/10.1109/ACCESS.2025.3549626'),
 ('Hebrail and Berard. Individual Household Electric Power Consumption, UCI.','https://doi.org/10.24432/C58K54')]
RAW=defaultdict(dict); ROUTES=defaultdict(set)
for lang in LANGS:
    for row in csv.DictReader((ROOT/'sorting'/'exact-slot-sort'/lang/'benchmarks/timings.csv').open()):
        key=(lang,row['family'],int(row['n']),row['method'])
        rep=int(row['rep'])
        assert rep not in RAW[key] and int(row['elapsed_ns'])>0
        RAW[key][rep]=int(row['elapsed_ns'])/int(row['n']); ROUTES[key].add(row['route'])
METHODS={lang:{k[3] for k in RAW if k[0]==lang} for lang in LANGS}
def cell(lang,fam,n,candidate):
    records={m:RAW[lang,fam,n,m] for m in METHODS[lang]}
    assert all(set(vals)==set(range(1,6)) for vals in records.values())
    baselines=[m for m in records if m not in CANDIDATES and not m.endswith('-native')]
    typed=[m for m in records if m not in CANDIDATES and m.endswith('-native')]
    elapsed={m:median(v.values()) for m,v in records.items()}
    best=min(baselines,key=elapsed.get); ty=min(typed,key=elapsed.get) if typed else None
    ratios=[records[best][i]/records[candidate][i] for i in range(1,6)]
    return dict(language=lang,family=fam,n=n,method=candidate,candidate_ns=elapsed[candidate],
        baseline=best,baseline_ns=elapsed[best],ratio=elapsed[best]/elapsed[candidate],
        paired_min=min(ratios),paired_median=median(ratios),paired_max=max(ratios),
        typed=ty or '',typed_ns=elapsed[ty] if ty else '',route=' / '.join(sorted(ROUTES[lang,fam,n,candidate])))
def langpage(c,s,lang,pg):
    slug=s['slug']; y=header(c,'Performance / '+DISPLAY[lang],DISPLAY[lang]+' performance')
    y=para(c,54,y,504,SETUPS[lang],10.5,13.5)-13
    y=para(c,54,y,504,'Figure. Median of paired baseline/candidate time ratios at 65,536 keys. Right of 1 means the candidate finished sooner. Each page uses its own logarithmic scale. Each row uses the quickest baseline with matching input and output types. Times in the last column are candidate ns/key.',10,13)-17
    vals=[cell(lang,f,65536,slug) for f in SCENARIOS]
    chart_rows=[(SCENARIOS[v['family']],v['paired_median'],ABBR.get(v['baseline'],v['baseline']),f"{v['candidate_ns']:.2f}") for v in vals]
    y=comparison_plot(c,y,chart_rows,'ns/key')
    text(c,54,y,'At 262,144 keys',12,'Helvetica-Bold'); y-=18
    text(c,54,y,'Input',8.2,'Helvetica-Bold',MUTED);right(c,291,y,'Candidate',8.2,'Helvetica-Bold',MUTED);right(c,370,y,'Best baseline',8.2,'Helvetica-Bold',MUTED);text(c,395,y,'Baseline method',8.2,'Helvetica-Bold',MUTED)
    for f in ('aligned_jitter','nondyadic_triple','uniform64'):
        v=cell(lang,f,262144,slug);y-=15;text(c,54,y,SCENARIOS[f],9);right(c,291,y,f"{v['candidate_ns']:.2f}",9);right(c,370,y,f"{v['baseline_ns']:.2f}",9);text(c,395,y,ABBR.get(v['baseline'],v['baseline']),8.5)
    y-=14
    if lang in ('python','ruby'):
        v=cell(lang,s['focus'],65536,slug)
        msg=f"Different representation: on {SCENARIOS[s['focus']].lower()}, the fastest pre-existing typed-array baseline took {v['typed_ns']:.2f} ns/key. The candidate took {v['candidate_ns']:.2f} with ordinary objects. The main chart charges conversion in both directions for typed-library contenders."
    else:msg='All sort calls include scratch allocation, fallback and output writes. The five measured repetitions use identical inputs across methods. Full per-method times, route labels and input-generation code accompany the paper.'
    y=para(c,54,y,504,msg,9.7,12.5)
    assert y>45,(slug,lang,y)
    footer(c,s['title'],pg)

PEERS={
 'dyadic-strict':('dyadic-one-spill','One-Spill Sort','aligned_jitter','one_late','How much does a spare slot change the cost of exact placement?'),
 'dyadic-one-spill':('dyadic-strict','Exact Slot Sort','one_late','two_late','Does a one-key repair save the preceding scatter when the final key collides?'),
 'dyadic-pair-buckets':('dyadic-one-spill','One-Spill Sort','half_shift','nondyadic_triple','What happens when the collision budget moves from one per array to one per bucket?'),
 'spacing-pair-sort':('dyadic-pair-buckets','Twin-Bucket Sort','nondyadic_triple','aligned_jitter','Does rounding the width down recover a nonbinary sampling interval, and what does the larger table cost on an already aligned grid?'),
 'mean-width-pair-sort':('spacing-pair-sort','Any-Spacing Pair Sort','trace_seconds','nondyadic_jitter','Does division into at most n cells beat a shift-only map with up to 2n+1 cells when both algorithms have the same acceptance guarantee?')}
def peerpage(c,s):
    slug=s['slug'];peer,peername,f1,f2,question=PEERS[slug]
    y=header(c,'Paired comparison','Changing the placement rule')
    y=para(c,54,y,504,question,13,17)-15
    y=para(c,54,y,504,'The following medians use the same five fixtures as the language charts. They compare this implementation directly against '+peername+'. Each row reports nanoseconds per key at n = 65,536. A pass through the specialized implementation has no guarantee of better elapsed time.',10.5,14)-20
    for f in (f1,f2):
        text(c,54,y,SCENARIOS[f],15,'Helvetica-Bold');y-=19
        text(c,54,y,'Language',9,'Helvetica-Bold',MUTED);right(c,229,y,'This study',9,'Helvetica-Bold',MUTED);right(c,360,y,peername,9,'Helvetica-Bold',MUTED);right(c,551,y,'Peer time / study time',9,'Helvetica-Bold',MUTED);rule(c,y-6)
        for lang in LANGS:
            a=median(RAW[lang,f,65536,slug].values());b=median(RAW[lang,f,65536,peer].values())
            y-=19;text(c,54,y,DISPLAY[lang],10);right(c,229,y,f'{a:.2f}',10);right(c,360,y,f'{b:.2f}',10);right(c,551,y,f'{b/a:.2f}x',10,color=TEAL if b>a else ORANGE)
        y-=32
    y=section(c,y,'How often did it beat the baseline panel?','Across the 44 family/size combinations the numbers of lower medians than the fastest same-container baseline were '+', '.join(f"{DISPLAY[lang]} {sum(cell(lang,f,n,slug)['ratio']>1 for f,n in {(f,n) for l,f,n,m in RAW if l==lang and m==slug})}/44" for lang in LANGS)+'. These are descriptive counts. Small differences are particularly vulnerable to host variability. The Python and Ruby panels also report a typed-array comparison separately.')
    assert y>43
    footer(c,s['title'],3)

def missing_page(c, study, folder):
    y = header(c, 'Missing observations', 'How many empty strata can the fit tolerate?')
    y = section(c, y, 'A sufficient budget', 'Suppose n > 0 observations occupy distinct strata among n+g consecutive integer strata of a common positive width D. The grid origin is arbitrary and each observed key may lie anywhere in its stratum. If gD <= n, the fitted width W = floor((max-min)/n)+1 is at most D+1. Every permutation completes the two-record scatter.')
    y = section(c, y, 'Proof and sharpness', 'The observed span is strictly below (n+g)D. Under the budget this is at most n(D+1), giving W <= D+1. Two keys whose source indices differ by at least two are at least D+1 apart. A width-W output bucket can therefore hold at most two observed keys. For every n >= 4, let D=1 and take 0,1,...,n-2,2n. Here g=n+1 and W=3, so 0,1,2 collide in every order. Lean checks both quantified statements. This gives sharpness over the full family. Individual inputs outside the budget can still succeed.')
    y = section(c, y, 'Timing exactly at the sufficient bound', 'We shuffled 60,000 keys after omitting 1,000 of 61,000 consecutive 60-second UCI meter timestamps. A second family had jitter inside width-60 strata and attained the minimum two-apart distance. Each trial used a fresh seeded permutation. A third family introduced a distant outlier. The table reports the median of five trials in ns/key on the real missing-timestamp family.')
    with (folder.parent / 'benchmarks/missing-cells/comparison.csv').open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 15
    for x, title in [(54,'Language'),(160,'Mean-Width'),(258,'Baseline'),(350,'Fastest tested comparator')]:
        text(c,x,y,title,8.4,'Helvetica-Bold',MUTED)
    rule(c,y-5)
    for ln in LANGS:
        r = next(r for r in rows if r['family']=='uci_seconds_1000_holes' and r['language']==ln)
        y-=19
        text(c,54,y,DISPLAY[ln],10)
        right(c,213,y,format(float(r['median_ns_per_key']),'.2f'),10)
        right(c,296,y,format(float(r['baseline_median_ns_per_key']),'.2f'),10)
        text(c,350,y,ABBR.get(r['matching_baseline'],r['matching_baseline']),9)
    y-=29
    y = section(c,y,'The same theorem gave different timing results','All five implementations accepted every missing-clock and jittered input and rejected every outlier input. C++ and Rust led their controls on the real clock, Java was within one percent, and Python and Ruby lost. All five lost on the jittered and outlier controls. This separate 900-call experiment does not contribute to the 44-cell counts in the primary study.')
    source(c,54,y,'Companion fixtures, five-language timings, estimator and source-cell geometry.','https://github.com/xdlbx/algorithms/tree/main/sorting/mean-width-pair-sort/python/benchmarks/missing-cells')
    assert y > 47
    footer(c,study['title'],9)

LARGE_FAMILIES = {
    'timestamp_ns_strata': 'Jittered timestamp strata',
    'uniform_u64': 'Full-width random words',
    'unsigned_edges_skew': 'Skewed unsigned edges',
    'signed_i64_deltas': 'Signed deltas (encoded)',
    'finite_binary64': 'Finite binary64 (encoded)',
    'ascii8_identifiers': 'Eight-byte ASCII IDs (encoded)',
    'uci_voltage_centivolts': 'Real meter voltage',
}
PACKAGE_LANGS = ('python', 'java', 'rust', 'ruby')


def large_page(c, study, page_number):
    title = study['title']
    path = ROOT / 'sorting/exact-slot-sort/python/benchmarks/large-inputs/comparison.csv'
    with path.open() as handle:
        data = {(r['family'],r['language']): r for r in csv.DictReader(handle)
                if r['method'] == study['slug']}
    assert set(data) == {(f, lang) for f in LARGE_FAMILIES for lang in PACKAGE_LANGS}
    assert all(int(r['n']) == 1048576 and int(r['measured_count']) == 3 for r in data.values())
    y = header(c, 'Million-key experiment', 'What changes at 1,048,576 keys?')
    y = para(c,54,y,504,'Seven workloads each used a warm-up input and three measured seeds. Each language sorted the same 64-bit keys. The figures below use the median of the three paired time ratios, fastest comparable baseline divided by candidate. A ratio above 1 favors this algorithm. Small margins are sensitive to timing noise.',11,15)-21
    xx = [271,357,444,532]
    text(c,54,y,'Workload',9,'Helvetica-Bold',MUTED)
    for lang,x in zip(PACKAGE_LANGS,xx):
        right(c,x,y,DISPLAY[lang],9,'Helvetica-Bold',MUTED)
    rule(c,y-5)
    for family,label in LARGE_FAMILIES.items():
        y -= 24
        text(c,54,y,label,9.5)
        for lang,x in zip(PACKAGE_LANGS,xx):
            ratio = float(data[family,lang]['paired_median'])
            shade = TEAL if ratio > 1.05 else ORANGE if ratio < 0.95 else MUTED
            right(c,x,y,f'{ratio:.2f}x',10,'Helvetica-Bold',shade)
    y -= 30
    y = section(c,y,'Representation and order','Signed integers were mapped monotonically into unsigned words. Finite IEEE 754 binary64 keys used a reversible bit mapping, including subnormal extremes and a negative-zero-before-positive-zero tie rule. Exactly eight ASCII bytes were packed big-endian so unsigned and bytewise lexicographic orders agree. An independently sorted native reference checked each transformation. The timer starts with encoded keys. End-to-end costs for raw doubles, strings or records were outside this experiment.')
    y = section(c,y,'Real measurements','The UCI household meter series contributed the first 1,048,576 nonmissing voltage values, represented as integer centivolts and shuffled. It contains many repeated values. The other six inputs are synthetic controls. All ports were checked against a full reference sort for each timed input.')
    text(c,54,y,'Real voltage: median ns/key at 1,048,576 keys',12,'Helvetica-Bold')
    y-=18
    for x, label in [(54,'Language'),(175,'This algorithm'),(277,'Baseline'),(385,'Fastest matching comparator')]:
        text(c,x,y,label,8.4,'Helvetica-Bold',MUTED)
    rule(c,y-5)
    for lang in PACKAGE_LANGS:
        r=data['uci_voltage_centivolts',lang]
        y-=15
        text(c,54,y,DISPLAY[lang],9)
        right(c,227,y,format(float(r['candidate_ns']),'.2f'),9)
        right(c,309,y,format(float(r['baseline_ns']),'.2f'),9)
        text(c,385,y,ABBR.get(r['baseline'],r['baseline']),8.6)
    y-=23
    source(c,54,y,'Full large-input data, controls, paired ranges, type checks and reproduction.','https://github.com/xdlbx/algorithms/tree/main/sorting/exact-slot-sort/python/benchmarks/large-inputs')
    assert y>45, (title,y)
    footer(c,title,page_number)

def compiler_pages(c, study, algo):
    title = study['title']
    compiler = algo/'cpp/compiler-study'
    with (compiler/'summary.csv').open() as handle:
        rows = {(r['family'],int(r['n'])):r for r in csv.DictReader(handle)
                if r['profile']=='O3-native' and r['method']=='mean-certified'}
    assert len(rows)==14
    y = header(c,'Native code generation','Replacing division inside the scatter')
    y = section(c,y,'Invariant divisor','With B = 2^64, choose m = floor((B-1)/W) once per array. Let p = floor(xm/B), the high word of an unsigned product. The exact bucket is p plus one if x - pW is at least W, or p otherwise. Here x is the offset from the minimum key. This lower reciprocal works for every word x and positive word W.')
    y = section(c,y,'One range check for the whole input','When W > 1, let M = m+1 and e = MW-B. If R*e < B for the observed span R, every offset x in [0,R] has bucket floor(xM/B). An upper word multiply then suffices. Lean checks both quotient identities and the high-word certificate using the low word of MW. Width one uses the identity. Division by invariant integers and bounded-numerator reciprocals are established techniques.')
    y = section(c,y,'Compiler and experiment','Apple Clang 17 on an M1 Pro compiled generic and native ARM64 targets at O2 and O3. The generated scatter loops contained one UDIV for the original, one UMULH plus correction for the generic lower reciprocal, and one UMULH for the certified upper reciprocal. The identity path used neither. We timed 4,928 complete sorts across 11 methods and checked 6,198,300 quotients and 2,003 full-sort differentials in a sanitizer build.')
    text(c,54,y,'Original divide time / certified sorter time',12,'Helvetica-Bold');y-=17
    text(c,54,y,'Workload',8.8,'Helvetica-Bold',MUTED);right(c,359,y,'65,536 keys',8.8,'Helvetica-Bold',MUTED);right(c,526,y,'262,144 keys',8.8,'Helvetica-Bold',MUTED);rule(c,y-5)
    descriptions={'trace_seconds':'Meter timestamps','trace_voltage':'Meter voltage','nondyadic_strata':'Nonbinary strata','fullspan_strata':'Full-span strata','near_max':'Near uint64 maximum','dense':'Dense keys','uniform64':'Uniform random words'}
    for f,label in descriptions.items():
        y-=16;text(c,54,y,label,9.3)
        for n,x in [(65536,359),(262144,526)]:
            v=float(rows[f,n]['median_divide_over_method']);right(c,x,y,f'{v:.3f}x',9.3,color=TEAL if v>1 else ORANGE)
    y-=20
    y=para(c,54,y,504,'Ratios are medians of eight paired observations at O3 with native tuning. Removing a divide helped some strata and slowed the 65,536-key clock input. A separate 560-call libdivide comparison likewise favored different methods across inputs. The default keeps the original divide.',10,13)-13
    source(c,54,y,'Lemire et al. (2021), Integer division by constants: optimal bounds.','https://doi.org/10.1016/j.heliyon.2021.e07442')
    source(c,54,y-14,'Compiler source, assembly counts, paired timings and full comparison panel.','https://github.com/xdlbx/algorithms/tree/main/sorting/mean-width-pair-sort/cpp/compiler-study')
    assert y>62
    footer(c,title,11)

    with (algo/'python/benchmarks/native-binding/summary.csv').open() as handle:
        ffi={(r['language'],r['family'],r['contract'],int(r['n'])):r for r in csv.DictReader(handle)}
    y=header(c,'Calling from Python and Ruby','What an optimized kernel saves end to end')
    y=section(c,y,'Matched foreign-function control','Python and Ruby called a Clang O3 C++ implementation through a small C interface. A second entry point ran C++ standard sort through the same boundary. Ordinary list and Array calls include both conversions and writing the result back. Separate measurements used an existing uint64 NumPy array or mutable packed Ruby bytes. The C++ core copied into and out of its vector for every call.')
    y=section(c,y,'Five families, two sizes','Five measured fixtures followed one warm-up. Each final output was checked against an independent sort. The table uses 262,144 keys per input. It shows median end-to-end ns/key and the median paired time ratio of the fastest eligible library to the compiled Mean-Width call. The full diagnostic contains 1,200 method timings.')
    text(c,54,y,'Ordinary lists and arrays',12,'Helvetica-Bold');y-=18
    text(c,54,y,'Family',9,'Helvetica-Bold',MUTED)
    for x,h in [(281,'Python ns/key'),(352,'Ratio'),(482,'Ruby ns/key'),(550,'Ratio')]:
        right(c,x,y,h,8.5,'Helvetica-Bold',MUTED)
    rule(c,y-5)
    for f in ('trace_seconds','trace_voltage','stride_three','uniform64','skewed_outliers'):
        y-=20;text(c,54,y,SCENARIOS[f],9.5)
        for lang,x,b in [('python',281,352),('ruby',482,550)]:
            r=ffi[lang,f,'object',262144]
            v=float(r['paired_library_over_ffi'])
            right(c,x,y,format(float(r['ffi_ns_per_key']),'.2f'),9.5)
            right(c,b,y,f'{v:.2f}x',9.5,color=TEAL if v>1 else ORANGE)
    y-=28
    y=section(c,y,'Where the remaining time goes','On shuffled meter seconds, the end-to-end foreign call was 3.58x as fast as the pure Python implementation and 4.07x as fast as the pure Ruby implementation. About 88 percent of the end-to-end time was outside the foreign call in each runtime. An existing NumPy uint64 array took 4.91 ns/key and an existing packed Ruby byte string took 4.59 ns/key. Each packed result has its own input and output contract.')
    y=section(c,y,'Why the input still matters','The same native call lost on meter voltage. Repeated values force a collision fallback and give histogram or tally controls an advantage. Data representation and fast-path eligibility both matter to a usable package. These figures measure the study bridge. Package wrappers with additional validation have their own costs.')
    source(c,54,y,'Native study source, exact compiler flags, matching controls, raw timings and reproducible fixtures.','https://github.com/xdlbx/algorithms/tree/main/sorting/mean-width-pair-sort/python/benchmarks/native-binding')
    assert y>46
    footer(c,title,12)

    with (algo/'python/benchmarks/native-binding/package-summary.csv').open() as handle:
        public={(r['language'],r['family'],int(r['n'])):r for r in csv.DictReader(handle)}
    assert len(public)==20
    y=header(c,'Package implementation','What users get from the native API')
    y=section(c,y,'An opt-in, versioned call','The Python wheel and Ruby gem expose an optional checked native sorter for ordinary lists and Arrays. The standalone C++20 shared library implements ABI version 1 and can be built from the research sources. Conversion and in-place writeback are charged to the call. The default API remains available in each language.')
    y=section(c,y,'Matched input and output','This panel times the actual package entry point on the same five workload families as the study bridge. Candidate, pure implementation and established controls receive the same keys. Each displayed ratio is the median of five paired library/candidate times at 262,144 keys. Values above 1 favor the package.')
    for lang in ('python','ruby'):
        text(c,54,y,DISPLAY[lang]+' package',12,'Helvetica-Bold');y-=18
        for x,h in [(54,'Input'),(203,'Native ns/key'),(293,'Library ns/key'),(394,'Library/native'),(491,'Pure/native')]:
            text(c,x,y,h,8.5,'Helvetica-Bold',MUTED)
        rule(c,y-5)
        for f in ('trace_seconds','trace_voltage','stride_three','uniform64','skewed_outliers'):
            r=public[lang,f,262144];y-=16
            text(c,54,y,SCENARIOS[f],9)
            right(c,251,y,format(float(r['native_ns_per_key']),'.2f'),9)
            right(c,346,y,format(float(r['library_ns_per_key']),'.2f'),9)
            v=float(r['paired_library_over_public'])
            right(c,445,y,f'{v:.2f}x',9,color=TEAL if v>1 else ORANGE)
            right(c,534,y,format(float(r['paired_pure_over_public']),'.2f')+'x',9)
        y-=25
    y=section(c,y,'Practical limits','Moving the inner loop into compiled code changes its cost. The public wrapper still validates and transports data, and those costs depend on the runtime. Users can compare these full-call results with the separately timed prepacked study. Measurements are from one ARM64 machine. Public installation guides document the source build and the tested ABI.')
    source(c,54,y,'Versioned API measurements, baseline names and all original method timings.','https://github.com/xdlbx/algorithms/blob/main/sorting/mean-width-pair-sort/python/benchmarks/native-binding/package-results.md')
    assert y>46
    footer(c,title,13)

def build(s):
    slug=s['slug'];algo=ROOT/'sorting'/s['folder'];folder=algo/'python/paper'
    output=algo/(s['stem']+'.pdf');c=Canvas(str(output),pagesize=(612,792),invariant=1)
    c.setTitle(s['title']+' — '+s['subtitle']);c.setAuthor('Codex')
    y=header(c,'Sorting / research preprint / 27 November 2026',s['title'],s['subtitle'])
    y=section(c,y,'What problem does this solve?',s['use_case'])
    y=section(c,y,'Research question',s['problem'])
    y=section(c,y,'Algorithm',s['algorithm'])
    y=section(c,y,'Verified result',s['theorem'])
    y=section(c,y,'Worked example',s['example'])
    text(c,54,y,'One workload across five implementations',13,'Helvetica-Bold');y-=16
    y=para(c,54,y,500,('Recorded timestamps, shuffled. ' if s['focus']=='trace_seconds' else 'Constructed input. ')+'Median ns/key on '+SCENARIOS[s['focus']].lower()+', n = 65,536. Competitors receive the same container contract as the candidate.',9.8,12.3)-12
    text(c,54,y,'Language',8.5,'Helvetica-Bold',MUTED);right(c,244,y,'Candidate',8.5,'Helvetica-Bold',MUTED);right(c,348,y,'Best baseline',8.5,'Helvetica-Bold',MUTED);text(c,380,y,'Baseline method',8.5,'Helvetica-Bold',MUTED);rule(c,y-5)
    for ln in LANGS:
        v=cell(ln,s['focus'],65536,slug);y-=15;text(c,54,y,DISPLAY[ln],9.3);right(c,244,y,f"{v['candidate_ns']:.2f}",9.3);right(c,348,y,f"{v['baseline_ns']:.2f}",9.3);text(c,380,y,ABBR.get(v['baseline'],v['baseline']),8.8)
    assert y>50,(slug,y)
    footer(c,s['title'],1)
    y=header(c,'Evidence and method','Cost, scope and experiment')
    y=section(c,y,'Time and space',s['complexity'])
    y=section(c,y,'Scope and prior work',s['prior']+' '+s['limits'])
    y=section(c,y,'Measurements','The corpus has 19 families at 4,096 and 65,536 keys and six families at 262,144. Each of the 44 cells has a warm-up and five measured seeded inputs. Single-host timing used an Apple M1 Pro, macOS 15.7.7, no affinity pinning, and one timed harness at a time. Source, binaries and timing protocol differ across ecosystems. Comparisons in each language panel are paired on identical input values; elapsed times include the entire sort call. Input preparation and full output checks are outside the timer.')
    y=section(c,y,'Workload construction','The binary jitter family uses one random offset per width-65,536 cell. A half-cell shift retains its spacing. The spacing-five forced triple has three keys starting in one upper-rounded bin. The late-collision cases alter the final one or two keys while keeping the extrema. Other controls include sorted, reverse, dense, duplicate-heavy, skewed and uniform arrays. Real clock and voltage keys come from one UCI household; elapsed seconds and minutes are two encodings of the same readings and permutation.')
    y=section(c,y,'Verification and interpretation','Lean 4.36.0 checks the mathematical reference. Native implementations are separate and receive differential, edge and route tests. Benchmark values are medians across five observations, not confidence bounds. A fast path may be proven to accept every input in a family while still losing on latency to an existing sort.')
    text(c,54,y,'Primary sources and research artifacts',11,'Helvetica-Bold');y-=14
    for label,url in LINKS:source(c,54,y,label,url);y-=13
    source(c,54,y,'Verified source, full numerical tables and raw trials in the public algorithms repository.','https://github.com/xdlbx/algorithms/tree/main/sorting/'+s['folder'])
    assert y>44,(slug,y)
    footer(c,s['title'],2)
    peerpage(c,s)
    for pg,ln in enumerate(LANGS,4):langpage(c,s,ln,pg)
    if s['folder']=='mean-width-pair-sort':
        missing_page(c,s,folder)
    large_page(c,s,10 if s['folder']=='mean-width-pair-sort' else 9)
    if s['folder']=='mean-width-pair-sort':
        compiler_pages(c,s,algo)
    from release_page import release_pages
    release_pages(c,algo)
    if s['folder'] == 'exact-slot-sort':
        import runpy
        runpy.run_path(str(algo / 'csharp/benchmarks/figure.py'))['paper_page'](c, algo)
    from platform_page import portability_page
    portability_page(c, algo)
    c.save()
    cells=sorted({(lang,f,n) for lang,f,n,m in RAW if m==slug})
    rows=[cell(lang,f,n,slug) for lang,f,n in cells]
    with (folder/'comparison.csv').open('w',newline='') as fp:
        wr=csv.DictWriter(fp,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
if __name__=='__main__':
    assert len(STUDIES)==5
    for study in STUDIES:build(study)
