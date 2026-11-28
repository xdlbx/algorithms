"""Rebuild the three verified interval monographs and their GitHub figures."""
import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
import runpy
from statistics import median

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from interval_study_notes import STUDIES
from interval_study_data import read, write_measurements
from paper_style import header, footer, section, para, text, source, rule, right, TEAL, MUTED, INK, ORANGE
from rank_raster_transfer import build as build_transfer_figure

ROOT = Path(__file__).resolve().parents[4]
DISPLAY = {"python":"Python","java":"Java","rust":"Rust","ruby":"Ruby","cpp":"C++","go":"Go"}
PRIMARY = {"python":"cpython","ruby":"cruby","java":"java","rust":"rust","cpp":"cpp","go":"go"}


def fmt_time(ns):
    us = ns/1000
    return f"{us:,.3f}" if us < 0.1 else (f"{us:,.2f}" if us < 100 else f"{us:,.0f}")


def summary(leaf, lang, case, records, arm="confirmation", mode=None):
    candidates = [x for x in records if (x["language"],x["mode"],x["source"],int(x["width"]),x["capacity"],x["stage"]) ==
                  (lang,mode or PRIMARY[lang],*case,arm) and x["comparison"] == "independent"]
    if leaf.name == "rank-raster-profile" and lang in ("python","ruby"):
        candidates=[r for r in candidates if r["representation"]=="packed"]
    if not candidates:
        return None
    return max(candidates,key=lambda x: float(x["fraction"]))


def cases_for(slug, rows):
    pairs={(r["source"], int(r["width"]),r["capacity"]) for r in rows if r["source"] in ("ecg","cluster","taxi") }
    if slug=="cadence-fold-counter":
        order={"ecg":0,"cluster":1}
    else:
        order={"cluster":0,"taxi":1}
    return sorted(pairs,key=lambda v:(order.get(v[0],2),v[1],v[2]))


def label(c):
    name,w,cap=c
    if name=="ecg": return f"ECG {w}/{cap}"
    if name=="cluster": return f"Jobs {w}/{cap}" if cap!="" else f"Jobs {w//1000000} s"
    return f"Taxi {w:,} s"


def font(size, bold=False):
    for name in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else
                 "/System/Library/Fonts/Supplemental/Arial.ttf",
                 "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"):
        try: return ImageFont.truetype(name,size)
        except OSError: continue
    return ImageFont.load_default(size=size)


def chart(leaf, notes, langs, cases, rows):
    # Each column is paired independently. Do not average speedups across languages.
    width=1160
    left=130
    dx=(width-left-24)/len(cases)
    height=150+65*len(langs)+70
    img=Image.new("RGB",(width,height),"white")
    d=ImageDraw.Draw(img)
    d.text((26,16),notes["title"],font=font(32,True),fill="#17303a")
    d.text((27,58),"Fastest independent control time / candidate time   •   1.00× = equal",font=font(21),fill="#4e656e")
    for j,c in enumerate(cases):
        d.text((left+(j+.5)*dx,111),label(c),anchor="mm",font=font(16,True),fill="#294d55")
    for i,lang in enumerate(langs):
        y=137+i*65
        d.text((26,y+29),DISPLAY[lang],anchor="lm",font=font(19,True),fill="#17303a")
        for j,c in enumerate(cases):
            x=left+j*dx
            m=summary(leaf,lang,c,rows)
            if m and m["resolved"]=="1":
                v=1/float(m["fraction"])
                color="#c7e7df" if v>=1/.9 else "#e7f1ef" if v>=1 else "#f1dfd2" if v<.8 else "#f4ede5"
                value=f"{v:.2f}×"
            else: color,value="#e9edef",("Timer" if m else "—")
            d.rounded_rectangle((x+3,y+3,x+dx-3,y+54),radius=5,fill=color)
            d.text((x+dx/2,y+28),value,anchor="mm",font=font(19,True),fill="#18333a")
    d.text((26,height-56),"Most conservative confirmation-worker median across applicable studies. Below 1.00× favors a competitor.",font=font(16),fill="#4e656e")
    note = ("Python and Ruby use prepacked native-word buffers. Their ordinary-array timings are included in the study."
            if leaf.name == "rank-raster-profile" else
            "Each language uses its primary runtime. Timer marks observations below the study's measurement resolution.")
    d.text((26,height-31),note,font=font(14),fill="#4e656e")
    img.save(leaf/"python/paper/readme-comparison.png")


def dataset_text(slug):
    if slug=="cadence-fold-counter":
        return "The table uses confirmation subjects and source shards. ECG widths are sample ticks; job widths are 100 ms units. Labels show width/capacity. Each arm uses eight distinct records for these cells."
    if slug=="peak-pair-profile":
        return "Each arm uses eight physically distinct public inputs per source. Job widths are expressed in seconds on the chart, with timestamps kept at microsecond precision. The original public data and all comparison trials are linked in the algorithm README."
    return "Each column uses eight distinct November dates. The figure takes the lower confirmation-worker median speedup for each language and width. The release also requires the discovery arm and every individual paired date to win."


def paired_chart(pdf, y, leaf, lang, cases, records):
    points=[]
    for case in cases:
        disc=summary(leaf,lang,case,records,"discovery")
        conf=summary(leaf,lang,case,records,"confirmation")
        if disc and conf and disc["resolved"]=="1" and conf["resolved"]=="1":
            points.append((case,1/float(disc["fraction"]),1/float(conf["fraction"]),conf["leaders"]))
    if not points:
        return y
    text(pdf,54,y,"Discovery and confirmation speed",12,"Helvetica-Bold"); y-=21
    text(pdf,54,y,"Open circle: discovery. Solid circle: confirmation. Vertical line: equal time.",8.5,color=MUTED)
    y-=17
    span=max(1,math.ceil(max(abs(math.log2(v)) for _,a,b,_ in points for v in (a,b))))
    def xx(v):return 300+math.log2(v)*120/span
    first=y
    for c,a,b,leaders in points:
        text(pdf,55,y-3,label(c),8.3)
        pdf.setStrokeColor(INK);pdf.setLineWidth(1)
        pdf.line(xx(a),y,xx(b),y)
        pdf.setFillColorRGB(1,1,1);pdf.setStrokeColor(INK)
        pdf.circle(xx(a),y,3,fill=1,stroke=1)
        pdf.setFillColor(TEAL);pdf.setStrokeColor(TEAL)
        pdf.circle(xx(b),y,2.6,fill=1,stroke=1)
        items=leaders.split("|")
        def counts(i):
            splitter="=" if "=" in i else ":"
            try:return int(i.rsplit(splitter,1)[-1])
            except ValueError:return 0
        common=max(items,key=counts).split("=")[0].split(":")[0]
        right(pdf,553,y-3,common,7.5,color=MUTED)
        y-=15
    pdf.setStrokeColor(MUTED);pdf.setLineWidth(.4);pdf.setDash(2,2)
    pdf.line(xx(1),first+5,xx(1),y+9);pdf.setDash()
    text(pdf,xx(2**-span)-10,y-3,f"{2**-span:g}x",7.5,color=MUTED)
    text(pdf,xx(1)-4,y-3,"1x",7.5,color=MUTED)
    text(pdf,xx(2**span)-8,y-3,f"{2**span:g}x",7.5,color=MUTED)
    right(pdf,553,y-3,"Most frequent confirmation leader",7.0,color=MUTED)
    return y-22


ALGORITHMS = {
    "rank-raster-profile": [
        "1. Normalize by the first timestamp and bound the dense workspace.",
        "2. For each sorted tick x at index i, set mark[x+1] = i+1.",
        "3. Fill F[t] with the largest mark seen through t.",
        "4. For each phase column p, maximize successive differences of F.",
        "5. Tally the column maxima and return their sparse histogram."
    ],
    "cadence-fold-counter": [
        "1. Split sorted indices into lanes of stride c.",
        "2. In a lane, follow z[k] = x[k] - k*w; track record M and minimum m.",
        "3. At a new record or the end, emit (m,M] modulo w if m<M.",
        "4. A descent of w excludes every phase; otherwise take the union U.",
        "5. Return w minus the number of integer residues in U."
    ],
    "peak-pair-profile": [
        "1. Bound every phase peak below by L from short dense event ranges.",
        "2. Visit zero-based ranks L, 2L+1, 3L+2, ... below n.",
        "3. For each visit, mark both neighbors of its aligned-bin boundary.",
        "4. Take the load envelope of marked pairs and the floor L.",
        "5. Tally the number of phases at each envelope height."
    ]
}


def build(leaf):
    slug=leaf.name
    info=STUDIES[slug]; title=info["title"]
    paper=leaf/"python/paper"
    write_measurements(leaf)
    rows=read(paper/"comparisons.csv")
    audit=json.loads((paper/"eligibility.json").read_text())
    langs=[l for l in DISPLAY if l in audit["entries"]]
    cases=cases_for(slug,rows)
    chart(leaf,info,langs,cases,rows)
    pdf=Canvas(str(leaf/(title.replace(" ","-")+".pdf")), pagesize=letter,pageCompression=1,invariant=1)
    pdf.setTitle(title);pdf.setAuthor("Algorithms research collection")
    pg=0
    def new(label_,title_,sub=None):
        nonlocal pg
        pg+=1
        return header(pdf,label_,title_,sub)
    def end():footer(pdf,title,pg)
    def prose(y,label_,body): return section(pdf,y,label_,body,504)
    y=new("Intervals · research paper",title,info["sub"])
    y=prose(y,"What problem does this solve?",info["use_case"])
    y=prose(y,"Research question",info["question"])
    y=prose(y,"Verified result",info["result"])
    y=prose(y,"Worked example",info["example"])
    y=prose(y,"Measured result",audit["headline"])
    platform = ("The primary study used an Apple M1 Pro with macOS 15.7.7. A separate Linux experiment tested AMD EPYC and Intel Xeon processors."
                if slug == "rank-raster-profile" else "All measurements were made on one Apple M1 Pro, arm64, macOS 15.7.7.")
    y=prose(y,"Scope",platform+" The records were collected independently of the method. The translated-grid queries and timing harness were designed for this study.")
    text(pdf,54,y,"Algorithm",13.5,"Helvetica-Bold");y-=19
    for line in ALGORITHMS[slug]:
        text(pdf,59,y,line,9.2,"Courier");y-=17
    end()
    y=new("Method and scope","Cost, scope and experiment")
    for a,k in (("Algorithm","method"),("Cost and input contract","cost"),("Experimental design","design"),("Competing methods","controls")):
        y=prose(y,a,info[k])
    end()
    y=new("PAIRED COMPARISON","Paired comparison","Measured speed across application workloads")
    y=para(pdf,54,y,504,dataset_text(slug))-12
    figure=Image.open(paper/"readme-comparison.png")
    h=504*figure.height/figure.width
    pdf.drawImage(ImageReader(figure),54,y-h,width=504,height=h)
    y-=h+23
    y=prose(y,"Reading the figure","For each independent input, divide the candidate time by the fastest eligible competing time on that same input. The figure takes the reciprocal of the median ratio. A 10% elapsed-time reduction corresponds to at least 1.111 times as fast. Repeat timing workers use the same physical inputs.")
    end()
    for lang in langs:
        y=new("Language study",DISPLAY[lang]+" performance")
        y=prose(y,"Release decision",audit["entries"][lang]["reason"])
        if not any(r["language"]==lang for r in rows):
            y=prose(y,"Evidence","The standalone port and its correctness tests are included. An independent performance panel for this port is still open.")
        else:
            y=para(pdf,54,y,504,"Confirmation figures below use the worker with the larger median candidate/control ratio at each setting. Speed is fastest control / candidate. Time is the candidate median in microseconds. Wins count independent groups with a strict advantage over every eligible comparison.")-16
            text(pdf,54,y,"Workload",9,"Helvetica-Bold");right(pdf,298,y,"Candidate (us)",9,"Helvetica-Bold");right(pdf,403,y,"Paired speed",9,"Helvetica-Bold");right(pdf,548,y,"Winning groups",9,"Helvetica-Bold");y-=16
            for case in cases:
                r=summary(leaf,lang,case,rows)
                if not r:continue
                text(pdf,54,y,label(case),10);right(pdf,298,y,fmt_time(float(r["candidate_ns"])),10)
                right(pdf,403,y,f'{1/float(r["fraction"]):.3f} x' if r["resolved"]=="1" else "Timer limit",10);right(pdf,548,y,f'{r["wins"]}/{r["groups"]}',10)
                y-=25
            y-=14
            y=paired_chart(pdf,y,leaf,lang,cases,rows)
            if slug=="rank-raster-profile" and lang in ("python","ruby"):
                y=prose(y,"Input representation","Table values use the explicit compiled companion and a prepacked native-word input. Ordinary arrays were also timed including conversion. Every returned profile is materialized in the calling language.")
            if slug=="rank-raster-profile" and lang in ("rust","java","cpp"):
                extra=audit["entries"][lang].get("sensitivity")
                if extra:y=prose(y,"Within-method implementation sensitivity",extra)
                if lang in audit["qualified"]:
                    width, = audit["entries"][lang]["public_evidence"]["widths"]
                    text(pdf,54,y,f"Shipped package at {width} seconds",13.5,"Helvetica-Bold");y-=21
                    text(pdf,54,y,"Worker / month",9,"Helvetica-Bold")
                    right(pdf,290,y,"Package (us)",9,"Helvetica-Bold")
                    right(pdf,433,y,"Median time reduction",9,"Helvetica-Bold")
                    right(pdf,550,y,"Faster dates",9,"Helvetica-Bold");y-=17
                    last_study = "literal-" if lang == "rust" else "package-"
                    package_rows = [r for r in rows if r["language"] == lang and int(r["width"]) == width
                                    and r["comparison"] == "independent" and r["worker"].startswith(last_study)]
                    for r in sorted(package_rows, key=lambda trial: (trial["worker"], trial["stage"] == "confirmation")):
                        month = "April" if r["stage"] == "discovery" else "November"
                        text(pdf,54,y,r["worker"].split("-")[-1]+" / "+month,9)
                        right(pdf,290,y,fmt_time(float(r["candidate_ns"])),9)
                        right(pdf,433,y,f'{100*(1-float(r["fraction"])):.2f}%',9)
                        right(pdf,550,y,f'{r["wins"]}/{r["groups"]}',9);y-=15
            if slug=="peak-pair-profile" and lang=="ruby":
                y=prose(y,"ZJIT and native challengers","At 5-second Google widths, ZJIT beat all other pure Ruby controls on all 16 inputs in both workers, with median reductions of 43% to 51%. A subsequent same-Array comparison included packing, native compute, and Ruby output. A compiled C++ control beat the Ruby candidate on every date in both workers.")
        end()
    y=new("Mathematical analysis","Proof and relationship to prior work")
    y=prose(y,"Derivation and proof boundary",info["theory"])
    y=prose(y,"Interpretation",info["limit"])
    y=prose(y,"Formal artifact",f"Check {info['proof']} using Lean 4.36.0 with warnings treated as errors. The audit beside the paper source prints theorem dependencies. The timing logs provide independent implementation checks. These are separate forms of evidence.")
    if slug == "rank-raster-profile":
        y = prose(y, "Transfer to stable merging", info["transfer"])
    if "data_credit" in info:
        y = prose(y, "Data sources and reuse", info["data_credit"])
    for name,url in info["sources"]:
        source(pdf,54,y,name,url);y-=21
    end()
    y=new("Public workload","Capacity queries on recorded events")
    y=prose(y,"Source selection and validation",info["design"])
    y=prose(y,"Independence and limitations","An event appears many times across widths or repeats. Counts of dates, subjects or source groups describe independent evaluation units within the declared split. Multiple months in the same city and dates in one trace are still related observations. Timing thresholds measure this host and the stated workload, with no population-wide performance guarantee.")
    y=prose(y,"Which implementations qualify?",audit["headline"])
    for l in langs:y=prose(y,DISPLAY[l],audit["entries"][l]["reason"])
    end()
    if slug == "rank-raster-profile":
        y = new("Independent replication", "Hardware and workload transfer")
        y = prose(y, "Same code, different processors", "Two fresh Ubuntu 24.04 virtual machines ran the unchanged C++ and Rust packages on all 16 yellow-taxi dates. One used an AMD EPYC 7763 and one an Intel Xeon 6975P-C. Three randomized rounds per worker included their previous best controls and manually unrolled frequency histograms with SSE2 prefixes. All 453,084 measured calls agreed with the full reference profile. Neither implementation met the prespecified rule on either machine.")
        y = prose(y, "New event stream", info["green_result"])
        transfer_image = build_transfer_figure(leaf, font)
        h = 504 * 685 / 1210
        pdf.drawImage(ImageReader(str(transfer_image)),54,y-h,width=504,height=h)
        y -= h + 18
        y = prose(y, "Reading the transfer", "Each pair compares methods on the same date in one worker. Repeated workers reuse dates. Different taxi services, years, sample sizes and time spans changed together. This study does not isolate a causal effect of density. The timing differences on the virtual machines include processor, operating-system and compiler effects.")
        source(pdf,54,y,"Archived Linux run, system descriptions and independent collector","https://github.com/xdlbx/algorithms/actions/runs/46102963551")
        end()
    y=new("Runtimes and reproducibility","Python and Ruby runtime sensitivity")
    y=prose(y,"Measured execution modes",audit["runtime"])
    runtime_case = {"cadence-fold-counter":("ecg",640,"8"),"peak-pair-profile":("cluster",5000000,""),
                    "rank-raster-profile":("taxi",60,"")}[slug]
    text(pdf,54,y,"Runtime measurements on "+label(runtime_case),12,"Helvetica-Bold");y-=22
    text(pdf,54,y,"Mode",9,"Helvetica-Bold");right(pdf,300,y,"Candidate (us)",9,"Helvetica-Bold")
    right(pdf,430,y,"Paired speed",9,"Helvetica-Bold");right(pdf,550,y,"Groups / wins",9,"Helvetica-Bold");y-=17
    for mode in ("cpython","pypy","cython","cruby","yjit","zjit","jruby"):
        lang = "ruby" if mode in ("cruby","yjit","zjit","jruby") else "python"
        r=summary(leaf,lang,runtime_case,rows,mode=mode)
        if r:
            text(pdf,54,y,mode,9);right(pdf,300,y,fmt_time(float(r["candidate_ns"])),9)
            right(pdf,430,y,f'{1/float(r["fraction"]):.3f} x',9)
            right(pdf,550,y,f'{r["groups"]} / {r["wins"]}',9);y-=16
    y-=7
    y=prose(y,"Reproducing the evidence","The language directories contain runnable code, correctness tests and installation examples. The python/benchmarks directory includes input assignments, workload recipes, oracle checks, raw timings and drivers. The comparisons.csv table contains figure values. Each Python and Ruby source module reached 100% of its measured lines and branches. The shared INTERVAL-TESTS.md guide reproduces these counts with pytest, Minitest and RSpec. Native instructions are outside that coverage denominator.")
    y=prose(y,"Releases and versions","A language release requires a specific language and public workload, paired reductions of at least 10% in discovery and confirmation, and strict wins across all named independent groups in two workers. The release record names its source revision and ships checked package bytes. Unreleased implementations remain available for research.")
    end()
    if slug == "rank-raster-profile":
        for appendix in ("python/benchmarks/pypy-900/figure.py", "ruby/benchmarks/packed-60/figure.py"):
            runpy.run_path(str(leaf / appendix))["paper_page"](pdf, leaf, new, end)
    from platform_page import portability_page
    portability_page(pdf, leaf)
    pdf.save()


if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("algorithms",nargs="*",default=list(STUDIES))
    for name in ap.parse_args().algorithms: build(ROOT/"intervals"/name)
