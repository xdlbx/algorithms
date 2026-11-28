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
LANGS=('cpp','java','rust','python','ruby')
DISPLAY=dict(cpp='C++',java='Java',rust='Rust',python='Python',ruby='Ruby')
SCENARIOS={'aligned_jitter':'Aligned jitter','half_shift':'Half-cell translation','nondyadic_jitter':'Jitter, spacing 7,501','nondyadic_triple':'Forced triple, spacing 5','one_late':'One late collision','two_late':'Two late collisions','many_pairs':'Many disjoint pairs','one_triple':'One triple','uniform64':'Uniform uint64','low_cardinality':'Low cardinality','sorted':'Already sorted','reverse':'Reverse order','nearly_sorted':'1% adjacent swaps','dense':'Dense distinct','stride_three':'Stride three','skewed_outliers':'Skew + extreme outliers','trace_minutes':'Meter clock, minutes','trace_seconds':'Meter clock, seconds','trace_voltage':'Measured voltage'}
STUDIES=[json.loads(p.read_text()) for p in sorted((ROOT/'sorting').glob('*/python/paper/study.json'))]
CANDIDATES={s['slug'] for s in STUDIES}
TEAL=HexColor('#08786E');INK=HexColor('#17303A');MUTED=HexColor('#4E656E');LIGHT=HexColor('#D9E5E5');GREY=HexColor('#F1F6F5');ORANGE=HexColor('#B05D2F')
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
def text(c,x,y,msg,size=10,font='Helvetica',color=INK):
    c.setFont(font,size);c.setFillColor(color);c.drawString(x,y,str(msg))
def right(c,x,y,msg,size=10,font='Helvetica',color=INK):
    c.setFont(font,size);c.setFillColor(color);c.drawRightString(x,y,str(msg))
def para(c,x,top,width,msg,size=11,leading=15,font='Times-Roman',color=INK):
    s=ParagraphStyle('p',fontName=font,fontSize=size,leading=leading,textColor=color)
    q=Paragraph(escape(msg),s);_,h=q.wrap(width,9999);q.drawOn(c,x,top-h);return top-h
def section(c,y,label,msg,width=500):
    text(c,54,y,label,13.5,'Helvetica-Bold');return para(c,54,y-9,width,msg)-18
def rule(c,y,x1=54,x2=558,color=LIGHT):
    c.setStrokeColor(color);c.setLineWidth(.55);c.line(x1,y,x2,y)
def header(c,group,title,sub=None):
    text(c,54,742,group.upper(),8.4,'Helvetica-Bold',TEAL)
    y=para(c,54,719,510,title,28,32,'Times-Bold')
    if sub:y=para(c,54,y-7,510,sub,14,18,'Times-Italic',MUTED)
    return y-24
def footer(c,title,pg):
    rule(c,41);text(c,54,26,title,8,'Helvetica',MUTED);right(c,558,26,str(pg),8,color=MUTED);c.showPage()
def source(c,x,y,label,url):
    text(c,x,y,label,8.5,'Helvetica',TEAL);c.linkURL(url,(x,y-2,x+c.stringWidth(label,'Helvetica',8.5),y+9),relative=0)
def langpage(c,s,lang,pg):
    slug=s['slug']; y=header(c,'Performance / '+DISPLAY[lang],DISPLAY[lang]+' performance')
    y=para(c,54,y,504,SETUPS[lang],10.5,13.5)-13
    y=para(c,54,y,504,'Figure. Median baseline time divided by candidate time at 65,536 keys. Right of 1 means the candidate finished sooner. Each page uses its own logarithmic scale. Each row uses the quickest baseline with matching input and output types. Times in the last column are candidate ns/key.',10,13)-17
    vals=[cell(lang,f,65536,slug) for f in SCENARIOS]
    lg=[math.log2(v['ratio']) for v in vals];a=min(-2,math.floor(min(lg)));b=max(2,math.ceil(max(lg)))
    left,end=177,341
    pos=lambda t:left+(math.log2(t)-a)/(b-a)*(end-left)
    rowh=17;top=y-23;bottom=top-rowh*(len(vals)-1)-6
    text(c,54,y,'Input',8.2,'Helvetica-Bold',MUTED);text(c,360,y,'Fastest baseline',8.2,'Helvetica-Bold',MUTED);right(c,558,y,'ns/key',8.2,'Helvetica-Bold',MUTED)
    ticks=sorted(set([a,0,b]+[i for i in range(a+1,b) if i%2==0]))
    for i in ticks:
        t=2**i; xx=pos(t);c.setStrokeColor(TEAL if i==0 else LIGHT);c.setLineWidth(.9 if i==0 else .45);c.line(xx,bottom,xx,y-7)
        label=f'{t:g}x' if i>=0 else f'1/{2**(-i)}'
        right(c,xx+5,y,label,7,color=MUTED)
    for i,v in enumerate(vals):
        yy=top-i*rowh; xx=pos(v['ratio']);zero=pos(1)
        text(c,54,yy-2,SCENARIOS[v['family']],8.15)
        c.setFillColor(TEAL if xx>=zero else ORANGE);c.rect(min(xx,zero),yy-1,max(.8,abs(zero-xx)),3.1,stroke=0,fill=1);c.circle(xx,yy+.5,2.3,stroke=0,fill=1)
        text(c,360,yy-2,ABBR.get(v['baseline'],v['baseline']),8.1);right(c,558,yy-2,f"{v['candidate_ns']:.2f}",8.3)
    y=bottom-20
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

def build(s):
    slug=s['slug'];algo=ROOT/'sorting'/s['folder'];folder=algo/'python/paper'
    output=algo/(s['stem']+'.pdf');c=Canvas(str(output),pagesize=(612,792),invariant=1)
    c.setTitle(s['title']+' — '+s['subtitle']);c.setAuthor('Codex')
    y=header(c,'Sorting / research preprint • 27 November 2026',s['title'],s['subtitle'])
    y=section(c,y,'Research question',s['problem'])
    y=section(c,y,'Algorithm',s['algorithm'])
    y=section(c,y,'Verified result',s['theorem'])
    y=section(c,y,'Worked example',s['example'])
    text(c,54,y,'One workload across five implementations',13,'Helvetica-Bold');y-=16
    y=para(c,54,y,500,'Median ns/key on '+SCENARIOS[s['focus']].lower()+', n = 65,536. Competitors receive the same container contract as the candidate.',9.8,12.3)-12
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
    source(c,54,y,'Verified source, full numerical tables and raw trials in the private algorithms repository.','https://github.com/xdlbx/algorithms/tree/main/sorting/'+s['folder'])
    assert y>44,(slug,y)
    footer(c,s['title'],2)
    peerpage(c,s)
    for pg,ln in enumerate(LANGS,4):langpage(c,s,ln,pg)
    c.save()
    cells=sorted({(lang,f,n) for lang,f,n,m in RAW if m==slug})
    rows=[cell(lang,f,n,slug) for lang,f,n in cells]
    with (folder/'comparison.csv').open('w',newline='') as fp:
        wr=csv.DictWriter(fp,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
if __name__=='__main__':
    assert len(STUDIES)==5
    for study in STUDIES:build(study)
