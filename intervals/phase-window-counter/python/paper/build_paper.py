"""Render the phase study with the collection's publication layout."""
import csv
from pathlib import Path
import sys

from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
ALGO = HERE.parents[1]
ROOT = ALGO.parents[1]
sys.path.insert(0, str(ROOT/'sorting/exact-slot-sort/python/paper'))
from paper_style import LANGUAGE_ORDER, DISPLAY, TEAL, MUTED, comparison_plot
from paper_style import text, right, rule, para, section, header, footer, source
from generate import FAMILIES, check_large_cases, summarize

TITLE = 'Phase Window Counter'
LANGS = LANGUAGE_ORDER[:4]
NAMES = {'full-event-sweep':'Endpoint sweep','sparse-event-sweep':'Endpoint sweep',
         'dense-difference':'Difference array','bitset':'Bitset','integer-bitset':'Bitset',
         'direct-binning':'Direct enumeration','direct-enumeration':'Direct enumeration',
         'key-occupancy-sweep':'Per-key sweep'}
URL = 'https://github.com/xdlbx/algorithms/tree/main/intervals/phase-window-counter'
SOURCES = [
    ('Klee (1977). Can the measure of the union of intervals be computed in less than O(n log n) steps?', 'https://doi.org/10.1080/00029890.1977.11994336'),
    ('Simonoff and Udina. Measuring histogram stability when the anchor position is changed.','https://econ-papers.upf.edu/papers/133.pdf'),
    ('Weber (2016). What Can We Learn from Correct Calculation of Histograms?', 'https://ww2.amstat.org/meetings/proceedings/2016/data/assets/pdf/389648.pdf'),
    ('Hebrail and Berard. Individual Household Electric Power Consumption, UCI.','https://doi.org/10.24432/C58K54'),
]
SETUPS = {'python':'CPython 3.12.13 with ascending lists of integer keys. Controls include a full endpoint sweep, a difference array, a big-integer bitset and direct binning.',
          'java':'Corretto 25.0.5.1 with a 1 GiB heap. Primitive long arrays hold unsigned words. An independent per-key occupancy sweep joins the endpoint, dense and direct methods.',
          'rust':'rustc 1.95.0 with release optimization and native tuning. The interface accepts a u64 slice. Controls include an independent per-key sweep, endpoint sweep, dense difference, bitset and direct enumeration.',
          'ruby':'CRuby 4.0.6 without YJIT, using an Array of integer keys. Controls include endpoint sweep, dense difference, an integer bitset and direct enumeration.'}

def baselines(c,y,rows):
    labels=[(54,'Input'),(255,'Counter'),(346,'Baseline'),(389,'Baseline method')]
    for x,label in labels:text(c,x,y,label,8.5,'Helvetica-Bold',MUTED)
    rule(c,y-5)
    for name,r in rows:
        y-=19
        text(c,54,y,name,9.4)
        right(c,287,y,f"{r['candidate_median_ns']/1000:,.2f}",9.4)
        right(c,375,y,f"{r['baseline_median_ns']/1000:,.2f}",9.4)
        text(c,389,y,NAMES[r['baseline']],9.2)
    return y-23

def language_page(c,lang,stats,pg):
    y=header(c,'Performance / '+DISPLAY[lang],DISPLAY[lang]+' performance')
    y=para(c,54,y,504,SETUPS[lang],10.5,13.5)-13
    y=para(c,54,y,504,'Figure. Median of paired baseline/candidate time ratios at 8,192 keys. Right of 1 means the candidate finished sooner. The fastest eligible baseline is selected independently per input family. The final column shows median candidate microseconds per query.',10,13)-17
    rows=[]
    for f,label in FAMILIES.items():
        r=stats[lang,f,8192]
        rows.append((label,r['median_paired_baseline_over_candidate'],NAMES[r['baseline']],
                     format(r['candidate_median_ns']/1000,',.3f')))
    y=comparison_plot(c,y,rows,'us/query')
    text(c,54,y,'At 32,768 keys',12,'Helvetica-Bold');y-=19
    y=baselines(c,y,[(FAMILIES[f],stats[lang,f,32768]) for f in ('wide_gaps','shared_window','dense_exclusions','trillion_width')])
    wins=sum(r['candidate_median_ns']<r['baseline_median_ns'] for r in stats.values() if r['language']==lang)
    y=section(c,y,'Where it helps and where it loses',f'The counter had a lower median than the fastest eligible control in {wins} of 24 workload-size cells. Ordinary windows with a common intersection favor the two scans. The dense-exclusion family favored a difference array at 32,768, and a small bitset won on the clock trace.')
    if lang=='rust':
        y=para(c,54,y,504,'Timer limits affected disjoint windows at 8,192 and triplicates at 1,024. Both paired ratios are masked in the source table. Separate batches lasting at least 1 ms yielded 4.67 vs 39.28 ns per call on disjoint windows and 2.41 vs 27.09 ns on triplicates. These reuse warm inputs.',9.5,12)-10
    source(c,54,y,'Per-trial timings, exact counts and the benchmark implementation.',URL+'/'+lang)
    assert y>46
    footer(c,TITLE,pg)

def build():
    check_large_cases()
    stats,comparisons=summarize()
    c=Canvas(str(ALGO/'Phase-Window-Counter.pdf'),pagesize=(612,792),invariant=1)
    c.setTitle(TITLE+' — Counting admissible phases of a uniform integer grid')
    c.setAuthor('Codex')
    y=header(c,'Intervals / research preprint / 27 November 2026',TITLE,'Counting admissible phases of a uniform integer grid')
    y=section(c,y,'What problem does this solve?','A batch processor receives events at integer times and can handle at most c per fixed-length interval. The clock origin determines which events are grouped together. Before choosing a boundary convention, an engineer can count how many origins keep every batch within capacity. The table below uses constructed constraints. Separate tests replay timestamps from household electricity readings and earthquake records.')
    y=section(c,y,'Research question','Given sorted integer coordinates, a positive grid width w and a positive capacity c, how many of the w possible offsets keep every bin at or below capacity? This counts all acceptable ways to shift a time or spatial grid.')
    y=section(c,y,'Algorithm','For each pair of keys c positions apart, a grid boundary must lie strictly after the left key and at or before the right key. Intersect ordinary allowed residue intervals first. Clip the forbidden portions of wrapping intervals, sort and merge them, then subtract their union from the surviving range.')
    y=section(c,y,'Verified result','The Lean theorem count_exact proves that the executable returns the same number of phases as exhaustive occupancy counting for every sorted list of natural keys and positive width and capacity. With n at most c, every offset works. Native ports accept sorted unsigned 64-bit keys.')
    y=section(c,y,'Worked example','For keys [2,9,21,28], width 8 and capacity 1, the first pair excludes residue 2 and the last excludes residue 5. The middle pair is long enough to impose no restriction. Exactly six offsets survive: 0, 1, 3, 4, 6 and 7.')
    text(c,54,y,'One workload across four implementations',13,'Helvetica-Bold');y-=16
    y=para(c,54,y,500,'Shared admissible window, 32,768 sorted keys. Times are median microseconds per complete query across four observations.',9.8,12.3)-12
    y=baselines(c,y,[(DISPLAY[l],stats[l,'shared_window',32768]) for l in LANGS])
    assert y>42
    footer(c,TITLE,1)
    y=header(c,'Evidence and method','Cost, scope and experiment')
    y=section(c,y,'Time and space','Let m = max(0,n-c) and h be the retained clipped exclusions. The ports use O(1+m+h log(h+1)) word work. Python and Ruby allocate O(1+h) words. Java and Rust reserve space for all H wrapping pairs and use O(1+H) allocated words. Inputs arrive sorted.')
    y=section(c,y,'Scope and prior work','Klee studied union measure. Simonoff and Udina examined how the histogram anchor affects appearance, and Weber described regions of identical histogram shapes. Here the objective is the exact number of discrete offsets satisfying a capacity. Sorting endpoints, bitsets and dense differences are established comparators.')
    y=section(c,y,'Measurements','Ten families at 1,024 and 8,192 keys and four at 32,768 gave 24 workload-size cells, each with one warm-up and four measured fixtures. All ports received the same 96 measured inputs on one Apple M1 Pro, macOS 15.7.7. The 1,704 timed calls include internal allocations and exclude fixture loading and answer checking.')
    y=section(c,y,'Workload construction','Synthetic families plant ordinary or wrapping windows, sparse and dense exclusions, duplicate clusters, all-valid or impossible answers and widths above a trillion. Real slices use the UCI household meter clock. A full endpoint sweep runs everywhere. Width and work cutoffs govern dense arrays, bitsets and direct checks.')
    y=section(c,y,'Verification and interpretation','The Lean reference materializes pairs and orders the exclusions before counting their complement. The proof certifies results. The bounded-word ports have separate tests and operational bounds. Ratios use paired observations. Small measured durations are especially sensitive to timer resolution.')
    text(c,54,y,'Primary sources and research artifacts',11,'Helvetica-Bold');y-=14
    for label,url in SOURCES:source(c,54,y,label,url);y-=13
    source(c,54,y,'Verified source, full numerical tables and raw trials in the public algorithms repository.',URL)
    assert y>44
    footer(c,TITLE,2)
    y=header(c,'Paired comparison','Changing the counting rule')
    y=section(c,y,'Two scans versus a full endpoint sweep','Both methods count the same offsets. A full sweep collects forbidden endpoints globally. The candidate first restricts the feasible interval and sorts only the relevant exclusions. The tables compare the two directly at 32,768 keys. Times are median microseconds per query.')
    for f in ('shared_window','dense_exclusions'):
        text(c,54,y,FAMILIES[f],14,'Helvetica-Bold');y-=19
        for x,h in ((54,'Language'),(203,'Candidate'),(323,'Full sweep'),(435,'Paired speed ratio')):text(c,x,y,h,8.6,'Helvetica-Bold',MUTED)
        rule(c,y-5)
        for l in LANGS:
            r=next(r for r in comparisons if r['family']==f and r['n']==32768 and r['language']==l and NAMES[r['baseline']]=='Endpoint sweep')
            y-=17;text(c,54,y,DISPLAY[l],9.5)
            right(c,248,y,format(r['candidate_median_ns']/1000,',.2f'),9.5)
            right(c,372,y,format(r['baseline_median_ns']/1000,',.2f'),9.5)
            right(c,525,y,format(r['median_paired_baseline_over_candidate'],'.2f')+'x',9.5)
        y-=28
    y=section(c,y,'How often did it beat the baseline panel?','Across 24 cells, the candidate had a lower median runtime than the fastest eligible comparator in 8 cells in Python, 9 in Java, 11 in Rust and 10 in Ruby. A full sweep can lose to the candidate while a third method wins the same workload. The following charts select the quickest eligible baseline independently.')
    assert y>45
    footer(c,TITLE,3)
    for pg,lang in enumerate(LANGS,4):language_page(c,lang,stats,pg)
    y=header(c,'Million-key experiment','What changes at 1,048,576 keys?')
    y=section(c,y,'Six analytic answers','All four language implementations returned the expected count on each of six million-coordinate cases. These tests exercise correctness at scale. The elapsed comparisons in the main experiment stop at 32,768 keys.')
    cases=list(csv.DictReader((ALGO/'python/benchmarks/large-inputs/checks.csv').open()))
    names=['Repeated nonwrapping pairs','Translated pairs at the uint64 limit','One-minute clock','Duplicate triplet at the tail','Capacity equals the number of keys','Disjoint admissible windows']
    text(c,54,y,'Scenario',9,'Helvetica-Bold',MUTED);right(c,548,y,'Exact count in all four ports',9,'Helvetica-Bold',MUTED);rule(c,y-5)
    for name,r in zip(names,cases):
        y-=22;text(c,54,y,name,10);right(c,548,y,f"{int(r['expected']):,}",10)
    y-=31
    y=section(c,y,'From occupancy to intervals','An overloaded bin contains at least c+1 consecutive sorted occurrences, so a pair c positions apart shares that bin. Conversely, shared endpoints force the intervening keys into the same bin. For a short gap 0 < y-x < w the valid residues run from (x+1) mod w through y mod w, inclusive, in cyclic order. A zero gap forbids every offset.')
    y=section(c,y,'Why arbitrary exclusions can occur','For any nonempty interval [a,b] inside [1,w-2], use x=3iw+b and y=x+w-(b-a+1) at capacity one. The pair excludes just [a,b]. Separate pairs by more than a grid width. The count on their sorted union equals w minus the discrete measure of the chosen interval union. In bounded-word instances the constructed coordinates must fit.')
    y=section(c,y,'Reproduction','The retained CSVs include the six analytic answers and SHA-256 hashes. The primary paper tables check all four ports and every comparator against the shared fixture answers. The Rust supplement retains all 44 batches for timer-limited cases.')
    source(c,54,y,'Million-coordinate code, inputs and checked counts.',URL+'/python/benchmarks/large-inputs')
    assert y>45
    footer(c,TITLE,8)
    from release_page import release_pages
    release_pages(c,ALGO)
    from platform_page import portability_page
    portability_page(c, ALGO)
    c.save()

if __name__=='__main__':build()
