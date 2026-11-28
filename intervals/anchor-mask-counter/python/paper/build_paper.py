"""Regenerate the Anchor Mask Counter preprint and its GitHub figure from paired trials."""
from pathlib import Path
from statistics import median
from collections import defaultdict
import csv
import math
import sys

from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
LEAF = HERE.parents[1]
SHARED = LEAF.parents[1] / "sorting/exact-slot-sort/python/paper"
sys.path.insert(0, str(SHARED))
from paper_style import DISPLAY, LANGUAGE_ORDER, MUTED, TEAL, ORANGE
from paper_style import comparison_plot, footer, header, para, right, rule, section, source, text
from build_readme_charts import draw_comparison_grid

LANGS = LANGUAGE_ORDER[:4]
TITLE = "Anchor Mask Counter"
WEB = "https://github.com/xdlbx/algorithms/tree/89c6745d151acc00c1d9b53268228d95e5f42660/intervals/anchor-mask-counter"
BLOB = WEB.replace("/tree/", "/blob/")
FAMILIES = {
    "early_ordinary":"Early ordinary anchor", "early_wrap":"Early wrapping anchor",
    "late_wrap":"Late wrapping anchor", "singleton_anchor":"Singleton anchor",
    "broad_shared":"Broad common window", "no_short_empty":"No short pair, empty",
    "distributed_exclusions":"Scattered exclusions", "tiny_width":"32 possible offsets",
    "duplicate_cluster":"Duplicate cluster", "n_le_c":"Capacity covers input",
    "trace_clock_clear":"Meter clock, all valid", "trace_clock_overbooked":"Overbooked clock",
}
METHODS = {"phase-window":"Phase Window Counter", "anchor-scalar":"Candidate enumeration",
    "anchor-difference":"Projected difference", "endpoint-sweep":"Endpoint sweep",
    "dense-difference":"Full difference array", "bitset":"Full-width bitset",
    "direct":"Direct binning", "key-occupancy-sweep":"Per-key sweep", "occupancy-sweep":"Per-key sweep"}
BIG = ("early_wrap", "late_wrap", "no_short_empty", "trace_clock_clear")
CITATIONS = [
    ("Klee (1977). Can the measure of the union of intervals be computed in less than O(n log n) steps?",
     "https://doi.org/10.1080/00029890.1977.11994336"),
    ("Demaine, López-Ortiz and Munro (2000). Adaptive Set Intersections, Unions, and Differences.",
     "https://cs.uwaterloo.ca/~alopez-o/cspap/adaptive_set/"),
    ("Mula, Kurz and Lemire (2018). Faster Population Counts Using AVX2 Instructions.",
     "https://arxiv.org/abs/1611.07612"),
    ("Roughgarden. One-way communication and the Index problem.", "https://theory.stanford.edu/~tim/w15/l/l2.pdf"),
    ("Simonoff and Udina. Measuring histogram stability under changes in the anchor position.",
     "https://econ-papers.upf.edu/papers/133.pdf"),
    ("Hebrail and Berard. Individual Household Electric Power Consumption, UCI.", "https://doi.org/10.24432/C58K54")
]

def csvrows(path):
    with path.open(newline='') as handle:
        return list(csv.DictReader(handle))


def read_experiment(directory, raw_root, expected_fixtures, expected_cells):
    fixtures = {(r['family'],int(r['n']),int(r['rep'])):int(r['expected'])
                for r in csvrows(directory/'fixture-manifest.csv')}
    assert len(fixtures)==expected_fixtures
    checked = {}
    total = 0
    for lang in LANGS:
        groups = defaultdict(dict)
        for row in csvrows(raw_root/lang/'benchmarks/timings.csv'):
            f, n, rep = row['family'], int(row['n']), int(row['rep'])
            assert row['language'].lower()==lang and int(row['result'])==fixtures[f,n,rep]
            if not rep:
                continue
            ns,calls=int(row['elapsed_ns']),int(row['calls'])
            assert ns>0 and calls>0
            trial=groups[f,n,row['method']]
            assert rep not in trial
            trial[rep]=ns/calls
            total+=1
        checked[lang]=groups
    def read_table(filename, method=None):
        table={}
        for row in csvrows(directory/filename):
            if method is not None and row['baseline'] != method:
                continue
            l,f,n,baseline=row['language'].lower(),row['family'],int(row['n']),row['baseline']
            allraw=checked[l]
            cand,control=allraw[f,n,'anchor-mask'],allraw[f,n,baseline]
            assert set(cand)==set(control)==set(range(1,6))
            a,b=median(cand.values()),median(control.values())
            ratios=[control[i]/cand[i] for i in range(1,6)]
            measures={'candidate_median_ns':a,'baseline_median_ns':b,'paired_median':median(ratios),
                      'paired_min':min(ratios),'paired_max':max(ratios)}
            for name,value in measures.items():
                assert math.isclose(float(row[name]),value,rel_tol=1e-6,abs_tol=1e-6), (name,value,row)
            if filename=='comparison.csv':
                fastest=min(median(v.values()) for (family,size,method),v in allraw.items()
                            if family==f and size==n and method!='anchor-mask')
                assert math.isclose(fastest,b)
            assert (l,f,n) not in table
            table[l,f,n]={**row,**measures,'language':l,'n':n,'pairs':len(ratios),'sensitive':row['short_call_sensitive']=='yes'}
        assert len(table)==expected_cells
        return table
    return read_table('comparison.csv'), read_table('versus-phase-window.csv'),read_table('summary.csv','anchor-difference'),total


def fmt_us(ns):
    us=ns/1000
    return f'{us:.4f}' if 0 < us < 0.01 else f'{us:,.2f}'


def method_name(identifier):
    return METHODS.get(identifier,identifier.replace('-',' ').capitalize())


def absolute_table(c, y, rows, first='Input'):
    text(c,54,y,first,8.5,'Helvetica-Bold',MUTED)
    right(c,288,y,'Candidate (us)',8.5,'Helvetica-Bold',MUTED)
    right(c,385,y,'Baseline (us)',8.5,'Helvetica-Bold',MUTED)
    text(c,404,y,'Fastest comparator',8.5,'Helvetica-Bold',MUTED)
    rule(c,y-5)
    for label,v in rows:
        y-=17
        text(c,54,y,label,9.4)
        right(c,288,y,fmt_us(v['candidate_median_ns']),9.3)
        right(c,385,y,fmt_us(v['baseline_median_ns']),9.3)
        text(c,404,y,method_name(v['baseline']),8.5)
    return y-19


def language_page(c,lang,page,table,old):
    y=header(c,'Performance / '+DISPLAY[lang],DISPLAY[lang]+' performance')
    y=para(c,54,y,504,{'python':'CPython 3.12 and ordinary integer lists. Python uses an integer containing at most 64 significant live bits.', 'java':'Corretto 25 with primitive long arrays and unsigned comparisons. The Java API returns the count as an unsigned long bit pattern.', 'rust':'Optimized Rust on u64 slices. The mask is a single u64 with count_ones for final cardinality.', 'ruby':'CRuby 4.0 on Arrays of integers. The mask is bounded to 64 bits. The port repeatedly clears its lowest live bit for the final count.'}[lang],10.5,13.5)-13
    y=para(c,54,y,504,'Figure. Median paired baseline/candidate time ratio at 8,192 keys. Right of 1 favors the candidate. Each row uses the eligible control with the lowest median time. Short-call-sensitive ratios are masked. Absolute times are microseconds per complete count.',10,13)-17
    plotrows=[]
    for f,label in FAMILIES.items():
        r=table[lang,f,8192]
        plotrows.append((label,None if r['sensitive'] else r['paired_median'],method_name(r['baseline']),fmt_us(r['candidate_median_ns'])))
    y=comparison_plot(c,y,plotrows,'us/query',18,masked_label='Short call')
    text(c,54,y,'At 1,048,576 keys',12,'Helvetica-Bold');y-=18
    y=absolute_table(c,y,[(FAMILIES[f],table[lang,f,2**20]) for f in BIG])
    valid=[r for (l,f,n),r in table.items() if l==lang and not r['sensitive']]
    wins=sum(r['paired_median']>1 for r in valid)
    reliable=sum(r['paired_min']>1 for r in valid)
    y=section(c,y,'Where it helps and where it loses',f'Across {len(valid)} timing-resolved cells, the candidate had a paired median above one in {wins} and beat that control on all five fixtures in {reliable}. These descriptive counts exclude {28-len(valid)} short-call-sensitive cells. The old counter, enumeration and projected difference arrays are included in the controls.')
    source(c,54,y,'Raw timings, method order and batch call counts.',BLOB+'/'+lang+'/benchmarks/timings.csv')
    assert y>46,(lang,y)
    footer(c,TITLE,page)


def write_readme(table, previous, held):
    """Keep the algorithm landing page and the paper tied to the same checked data."""
    n=2**20
    lines=["At **1,048,576 keys** with an early wrapping witness, the grid has 4,294,967,311 possible offsets and the first short pair leaves eight. Times below include discovery and the full count. Both ratio columns are medians over five paired inputs.",
           "", "| Language | Anchor Mask (ms) | Fastest control (ms) | Fastest control | Control / Anchor | Previous counter / Anchor |",
           "| --- | ---: | ---: | --- | ---: | ---: |"]
    for lang in LANGS:
        v=table[lang,'early_wrap',n]
        prior=previous[lang,'early_wrap',n]
        lines.append(f"| {DISPLAY[lang]} | {v['candidate_median_ns']/1e6:.3f} | {v['baseline_median_ns']/1e6:.3f} | {method_name(v['baseline'])} | {v['paired_median']:.2f}× | {prior['paired_median']:.2f}× |")
    outcomes=[r for r in table.values() if not r['sensitive']]
    resolved=[r for r in held.values() if not r['sensitive']]
    wins=sum(r['paired_median']>1 for r in outcomes)
    interior_wins=sum(r['paired_median']>1 for r in resolved)
    lines+=["",f"Across the primary panel, the candidate had a lower paired time than the fastest eligible baseline in **{wins} of {len(outcomes)} timing-resolved cells**. The independent 64-offset panel fixed the answer at 32 and varied whether the excluded positions alternated or formed a contiguous edge. It won {interior_wins} of {len(resolved)} timing-resolved cells there. [Full primary comparison](python/benchmarks/comparison.csv) · [Interior-hole comparison](python/benchmarks/interior-holes/comparison.csv)."]
    java=held['java','ordinary_alternating',65536]
    ruby=held['ruby','ordinary_alternating',8192]
    lines+=["",f"The reproducible advantage was narrow. With an ordinary 64-phase anchor and alternating holes, Java at 65,536 keys ran **{java['paired_median']:.2f}×** as fast as its strongest control and Ruby at 8,192 ran **{ruby['paired_median']:.2f}×**. Both won on all five measured fixtures. All contiguous-hole conditions favored a baseline. No timing-resolved primary cell beat its fastest control on all five fixtures."]
    pilot = csvrows(LEAF/'python/benchmarks/discovery-pilot/timings.csv')
    originals=[int(r['elapsed_ns'])/int(r['calls']) for r in pilot if r['method']=='anchor-mask' and int(r['rep'])>0]
    final=table['python','no_short_empty',n]['candidate_median_ns']
    lines+=["", f"The first Python prototype spent {median(originals)/1e6:.1f} ms on a million-key query whose first two restrictive windows already contradicted each other. Fusing the contradiction check into discovery reduced the tested implementation’s median to {final/1000:.2f} µs on those inputs. This is a before/after diagnostic with different timing batches. [Original scout and trial data](python/benchmarks/discovery-pilot/) · [Final measurements](python/benchmarks/timings.csv)."]
    start,end="<!-- findings:start -->","<!-- findings:end -->"
    p=LEAF/'README.md'
    before,rest=p.read_text().split(start,1)
    _,after=rest.split(end,1)
    p.write_text(before+start+"\n"+"\n".join(lines)+"\n"+end+after)


def build():
    primary=LEAF/'python/benchmarks'
    table,old,_,total=read_experiment(primary,LEAF,168,112)
    supplement=primary/'interior-holes'
    held,_,projected,held_total=read_experiment(supplement,supplement,48,32)
    labels = defaultdict(list)
    for r in csvrows(primary/'summary.csv'):
        if r['baseline']!='anchor-difference':
            labels[r['language'].lower(),r['family'],int(r['n'])].append(r)
    without=[min(rows,key=lambda r:(float(r['baseline_median_ns']),r['baseline'])) for rows in labels.values()]
    unflagged_without=[r for r in without if r['short_call_sensitive']=='no']
    unflagged_with=[r for r in table.values() if not r['sensitive']]
    wins_without=sum(float(r['paired_median'])>1 for r in unflagged_without)
    wins_with=sum(r['paired_median']>1 for r in unflagged_with)
    main=[table[l,f,8192] for f in FAMILIES for l in LANGS]
    figure=[{**r,'paired_median':None if r['sensitive'] else r['paired_median']} for r in main]
    names={r['baseline']:method_name(r['baseline']) for r in main}
    draw_comparison_grid(HERE/'readme-comparison.png',TITLE,figure,FAMILIES,names,
                         'Gray cells mark short-call-sensitive measurements. All trials and ratios are retained in the data.', masked_label='Short call')
    with (HERE/'readme-comparison.csv').open('w',newline='') as dest:
        writer=csv.DictWriter(dest,fieldnames=list(main[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(main)
    c=Canvas(str(LEAF/'Anchor-Mask-Counter.pdf'),pagesize=(612,792),invariant=1)
    c.setTitle(TITLE+' — A short spacing witness for exact grid-phase counting')
    c.setAuthor('Algorithms research collection')
    y=header(c,'Intervals / research preprint / 27 November 2026',TITLE,'A short spacing witness for exact grid-phase counting')
    y=section(c,y,'What problem does this solve?','A service analyst asks how many alignments of a one-second reporting grid would keep its busiest interval under a fixed event limit. A tight burst may leave very few alignments worth checking. The count can help choose whether a fixed-window policy is feasible. The large-width burst below is constructed. The recorded-event comparisons elsewhere also time retrospective queries, rather than a running service.')
    y=section(c,y,'Research question','Given sorted integer coordinates, width w and capacity c, how many integer offsets of a uniform grid keep every bin at or below capacity? The earlier interval counter answered this by clipping and merging exclusions. Can a single close pair make even an enormous offset domain fit in one word?')
    y=section(c,y,'Algorithm','Two coordinates c places apart must have a grid boundary between them. When their gap is d < w, there are only d possible boundary residues. If d is at most 64, rotate these candidate offsets into consecutive word positions. Intersect their mask with each remaining constraint and return the population count.')
    y=section(c,y,'Verified result','Lean verifies the fused reference against exhaustive occupancy counting, including 64-bit masking, early rejection and reuse of bounds for wide inputs. A separate construction realizes every subset of d candidate residues and proves that exact one-pass counting requires at least d bits of state on that family.')
    y=section(c,y,'Worked example','With width 100, capacity 1 and keys [98,102,300,399], the first pair leaves 99,0,1,2. The middle gap excludes nothing. The final pair excludes offset 0. In local bit positions 0 through 3, mask 1111 becomes 1101, leaving three offsets.')
    text(c,54,y,'One workload across four implementations',13,'Helvetica-Bold');y-=16
    y=para(c,54,y,500,'Early wrapping witness, 8,192 keys, width 4,294,967,311. Median microseconds per complete query across five measured fixtures.',9.8,12.3)-12
    y=absolute_table(c,y,[(DISPLAY[l],table[l,'early_wrap',8192]) for l in LANGS],'Language')
    assert y>44
    footer(c,TITLE,1)

    y=header(c,'Evidence and method','Cost, scope and experiment')
    y=section(c,y,'Time and space','Let m = max(0,n-c). For a width at most 64 or when the scan finds an eligible pair, the array algorithm uses O(1+m) word operations and O(1) auxiliary words, even for huge w. An empty mask ends a scan early. Discovery also intersects broad ordinary windows and can stop on a contradiction. With no witness, it passes the accumulated bounds straight to the interval finish. With h retained exclusions the fallback takes O(1+m+h log(h+1)) word operations and up to O(1+m) scratch words.')
    y=section(c,y,'Scope and prior work','The pair constraint comes from Phase Window Counter. Set intersection, bit masks and interval union all have established literature. Our contribution is the witness-dependent bound for this counting problem, its checked implementation, and the explicit sorted-coordinate construction realizing all survivor patterns.')
    y=section(c,y,'Measurements',f'Twelve workload families at 1,024 and 8,192 keys and four at 1,048,576 give 28 cells per language. Each has one warm-up and five measured fixtures. All four ports share 168 checksummed inputs. The {total:,} measured method/fixture observations record total elapsed time and calls per batch. Comparisons divide by batch size, choose the fastest eligible median and pair ratios on identical fixtures.')
    y=section(c,y,'Workload construction','Tests vary witness position, whether it crosses residue zero, candidate size, capacity, duplicate clusters, infeasible intersections, scattered exclusions and broad fallback. Real ascending meter timestamps are tested under two grid settings. These are scenarios for testing a counting query, not evidence of a deployed application.')
    y=section(c,y,'Verification and interpretation','Single-host elapsed times on Apple M1 Pro. The API starts with sorted keys and times the complete call, batch loop and scalar answer check. Short-call-sensitive ratios are masked in the figures when either median is below one microsecond or a measured batch for the pair lasts under 50 microseconds. The cross-language implementations are tested separately from the Lean reference.')
    text(c,54,y,'Primary sources and research artifacts',11,'Helvetica-Bold');y-=13
    for name,url in CITATIONS:source(c,54,y,name,url);y-=13
    source(c,54,y,'Complete benchmark protocol, data, proofs and implementations.',WEB)
    assert y>43
    footer(c,TITLE,2)

    y=header(c,'Paired comparison','Changing the counting rule')
    y=section(c,y,'One word versus clipping and merging','The prior Phase Window Counter first intersects ordinary residue intervals and then clips and sorts the exclusions from wrapping intervals. The new path can handle a wrapping witness while the original window remains broad. An exploratory scout missed early contradictions. The released discovery pass also intersects ordinary constraints, so it can exit during the search. The following medians use 8,192 keys. Ratios compare the old counter directly against the new one.')
    for f in ('early_wrap','trace_clock_clear'):
        text(c,54,y,FAMILIES[f],14,'Helvetica-Bold');y-=19
        for x,label in ((54,'Language'),(193,'Anchor (us)'),(304,'Previous (us)'),(456,'Paired ratio')):text(c,x,y,label,8.6,'Helvetica-Bold',MUTED)
        rule(c,y-5)
        for l in LANGS:
            r=old[l,f,8192];y-=17
            text(c,54,y,DISPLAY[l],9.5)
            right(c,242,y,fmt_us(r['candidate_median_ns']),9.5);right(c,358,y,fmt_us(r['baseline_median_ns']),9.5)
            right(c,504,y,'Short call' if r['sensitive'] else f"{r['paired_median']:.2f}x",9.5)
        y-=27
    y=section(c,y,'What the additional controls isolate',f'Scalar enumeration uses the same first witness and tests each candidate individually. Projected difference uses the same witness and updates a short difference array before taking a prefix sum. Omitting the projected difference control changes apparent median wins from {wins_with}/{len(unflagged_with)} to {wins_without}/{len(unflagged_without)} timing-resolved primary cells. The full panel also includes full-domain bitsets and difference arrays, an endpoint sweep and direct binning. Every control receives the same sorted keys and includes its own setup cost.')
    y=para(c,54,y,500,'A witness bounds the work even on a timing loss. The strongest competitor can change with language, witness position or occupancy. Read the next four pages for the timed comparisons and the supplemental theorem page for the state lower bound.',10,13)
    assert y>45
    footer(c,TITLE,3)
    for pg,lang in enumerate(LANGS,4):language_page(c,lang,pg,table,old)

    y=header(c,'Formal result','Every surviving pattern can occur')
    y=section(c,y,'Why the first gap is sharp','At capacity one, the pair x,x+d for 0 < d < w permits exactly the d boundary offsets in the cyclic interval (x,x+d]. This remains true when the interval crosses zero. For many coordinates the surviving set can be disconnected. Lean checks the exact two-key count, including d=0 and d=w.')
    y=section(c,y,'Encoding any subset','Choose integers 1 <= d < w and an arbitrary selection among phases 1 through d. Start with the two keys 0,d. For each u from 1 through d, set k = 3+4(u-1) and emit x = kw+u. Emit x+w when u is selected and x+w-1 otherwise. A length-w gap is neutral. A length-(w-1) gap forbids just phase u. The gaps between successive blocks exceed a grid period, so they impose no further restriction. All encoded prefixes have exactly 2+2d keys.')
    y=section(c,y,'Read one bit with a common continuation','For any index r from 1 through d, put K=(3+4d)w. Append K+r-1 and K+r. These two coordinates have a unit gap permitting only phase r, and the preceding gap is neutral for every prefix. The final exact count is one if that phase was selected and zero otherwise. The same two-coordinate suffix works for every selection at a fixed r.')
    y=section(c,y,'A deterministic streaming lower bound','Two different d-bit selections disagree at some r. If an exact left-to-right counter had the same state after both prefixes, the common suffix would force equal answers, contradicting the construction. There must be at least 2^d distinct states and hence at least d bits in a fixed-width state encoding. Every coordinate in the construction is at most (3+4d)w+d. The lower bound applies to uint64 instances whenever that bound fits.')
    y=section(c,y,'What the proof covers','AnchorPatterns.vector_state_injective machine-checks the injection from Boolean vectors to states of any exact deterministic fold on these bounded sorted inputs. This is an Index-style reduction. The tested algorithm may revisit its input, and its constant-space word path assumes random access to sorted keys. The theorem gives a worst-case bound on a one-pass counter.')
    source(c,54,y,'Standalone Lean definitions, word-level proofs and streaming construction.',BLOB+'/AnchorMaskCounter.lean')
    assert y>44
    footer(c,TITLE,8)
    y=header(c,'Controlled experiment','Does fragmentation reward a word mask?')
    y=section(c,y,'A held-out family with matched cardinality','Each fixture has width 65,521 and starts with one 64-offset witness. Subsequent pairs have gap w-1 and each excludes exactly one phase. All four families exclude 32 distinct phases and retain 32. A contiguous edge of the candidate set is removed in one condition; alternating positions in the other. We independently vary whether the first witness wraps. All families use the same repeat ranks for the repeated exclusions.')
    y=section(c,y,'Compared with a short difference array',f'The supplemental panel includes eight workload-size cells at 8,192 and 65,536 keys and {held_total:,} measured observations. It uses a separate seed namespace. Entries below are median paired control/candidate ratios at 65,536 keys. The first table selects the fastest eligible competitor. The second isolates the projected difference array using exactly the same 64 candidate offsets.')
    pairs=[('ordinary_contiguous','Ordinary, contiguous'),('ordinary_alternating','Ordinary, alternating'),
           ('wrap_contiguous','Wrapping, contiguous'),('wrap_alternating','Wrapping, alternating')]
    for label,data in [('Against the fastest eligible method',held),('Against the projected difference array',projected)]:
        text(c,54,y,label,12,'Helvetica-Bold');y-=19
        text(c,54,y,'Hole geometry',8.5,'Helvetica-Bold',MUTED)
        for lang,x in zip(LANGS,(285,366,448,542)):
            right(c,x,y,DISPLAY[lang],8.5,'Helvetica-Bold',MUTED)
        rule(c,y-5)
        for family,name in pairs:
            y-=19;text(c,54,y,name,9)
            for lang,x in zip(LANGS,(285,366,448,542)):
                r=data[lang,family,65536];v=r['paired_median']
                right(c,x,y,'Short call' if r['sensitive'] else f'{v:.2f}x',9,color=TEAL if v>1 else ORANGE)
        y-=25
    eligible=[r for r in held.values() if not r['sensitive']]
    stable=sum(r['paired_min']>1 for r in eligible)
    wins=sum(r['paired_median']>1 for r in eligible)
    y=section(c,y,'Interpretation',f'The word path beat the fastest control by paired median in {wins}/{len(eligible)} cells, all with alternating holes, and on all five fixtures in {stable} cells. At 65,536 keys in Java with an ordinary anchor and alternating holes, its paired ratio was {held['java','ordinary_alternating',65536]['paired_median']:.2f}x. Every contiguous condition favored a control. Identical witness size and result cardinality can give different timing rankings.')
    source(c,54,y,'Supplemental generator, workloads, all controls, raw observations and paired ranges.',WEB+'/python/benchmarks/interior-holes')
    assert y>45
    footer(c,TITLE,9)
    from release_page import release_pages
    release_pages(c,LEAF)
    from platform_page import portability_page
    portability_page(c, LEAF)
    c.save()
    write_readme(table,old,held)


if __name__=='__main__':
    build()
