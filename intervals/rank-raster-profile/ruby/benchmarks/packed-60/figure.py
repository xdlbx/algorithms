"""Draw the same vector comparison in the Rank Raster paper and its README."""
import argparse
import csv
from dataclasses import dataclass
from io import BytesIO
import math
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
MODES = (("interpreter", "Interpreter"), ("yjit", "YJIT"), ("zjit", "ZJIT"))
INPUTS = (("packed", "Packed String"), ("ordinary", "Integer Array"))
ARMS = tuple((stage, worker) for stage in ("discovery", "confirmation") for worker in ("A", "B"))
PANELS = (
    ("extension-independent", "Rank via C extension", "vs. fastest independent method"),
    ("same-rank-boundary", "Identical Rank kernel", "C extension vs. Fiddle"),
    ("fiddle-legacy", "Rank via Fiddle", "vs. original competitor set"),
)
STUDY_LINK = "https://github.com/xdlbx/algorithms/tree/main/intervals/rank-raster-profile/ruby/benchmarks/packed-60"
PROOF_LINK = "https://github.com/xdlbx/algorithms/blob/main/intervals/rank-raster-profile/RankRasterProfile.lean"
WIDTH, HEIGHT = 648, 366
INK, MUTED, RULE, GAIN, LOSS = "#1d323d", "#50636a", "#c8d3d4", "#08796e", "#a24c33"


@dataclass(frozen=True)
class Arm:
    ratio: float
    candidate_ns: float
    wins: int
    resolved: int
    passes: int


@dataclass(frozen=True)
class Result:
    arms: tuple
    wins: int
    resolved: int
    passing: int

    @property
    def savings(self):
        return [100 * (1 - arm.ratio) for arm in self.arms if arm.resolved == 8]


def read_table(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def measurements(summary_path, decisions_path):
    endpoints = {key for key, _, _ in PANELS}
    expected = {(m, inp, key) for m, _ in MODES for inp, _ in INPUTS for key in endpoints}
    by_arm = {}
    for row in read_table(summary_path):
        mode, inp, endpoint = row["mode"], row["representation"], row["endpoint"]
        if endpoint not in endpoints:
            continue
        key = (mode, inp, endpoint, row["stage"], row["worker"])
        if key in by_arm:
            raise ValueError(f"Duplicate worker/month result {key}")
        wins, ties, losses, resolved = (int(row[k]) for k in ("wins", "ties", "losses", "resolved"))
        ratio, ns = float(row["median_ratio"]), float(row["median_candidate_ns"])
        if (int(row["dates"]) != 8 or wins + ties + losses != 8 or min(wins, ties, losses, resolved) < 0
                or resolved > 8 or not (math.isfinite(ratio) and ratio > 0 and math.isfinite(ns) and ns > 0)):
            raise ValueError(f"Invalid date counts or timing {key}")
        by_arm[key] = Arm(ratio, ns, wins, resolved, int(row["passes"]))
    if set(by_arm) != {(*key, *arm) for key in expected for arm in ARMS}:
        raise ValueError("Expected four specific worker/month results for each mode, input and endpoint")
    results = {}
    for row in read_table(decisions_path):
        key = (row["mode"], row["representation"], row["endpoint"])
        if key[2] not in endpoints:
            continue
        if key not in expected or key in results:
            raise ValueError(f"Unexpected or duplicate decision {key}")
        arms = tuple(by_arm[(*key, *arm)] for arm in ARMS)
        wins, resolved, passing = sum(a.wins for a in arms), sum(a.resolved for a in arms), sum(a.passes for a in arms)
        if (int(row["arms"]), int(row["dates"]), int(row["wins"]), int(row["resolved"]), int(row["passing_arms"])) != (
                4, 32, wins, resolved, passing):
            raise ValueError(f"Decision does not agree with the constituent arms {key}")
        if bool(int(row["primary"])) != (key == ("yjit", "packed", "extension-independent")):
            raise ValueError(f"Unexpected primary endpoint {key}")
        results[key] = Result(arms, wins, resolved, passing)
    if set(results) != expected:
        raise ValueError("Incomplete Ruby comparison decisions")
    return results


def text(c, x, y, message, size=11, bold=False, color=INK, align="left"):
    c.setFillColor(HexColor(color))
    c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    {"left": c.drawString, "right": c.drawRightString, "center": c.drawCentredString}[align](x,y,message)


def magnitude(value):
    if value == 0:
        return 0
    unit = 10 ** math.floor(math.log10(value))
    return next(m for m in (1, 2, 3, 5, 8, 10) if m * unit >= value) * unit


def change(value):
    if abs(value) < 0.005:
        return "0"
    if abs(value) < 0.1:
        return f"{value:+.2f}"
    return f"{value:+.1f}"


def saved_range(result):
    xs = result.savings
    if not xs:
        return "Unresolved"
    lo, hi = change(min(xs)), change(max(xs))
    return (lo if lo == hi else f"{lo} to {hi}") + "%"


def draw(c, results):
    c.saveState()
    c.setFillColor(HexColor("#ffffff"))
    c.rect(0, 0, WIDTH, HEIGHT, fill=1, stroke=0)
    text(c, 9, 345, "Elapsed time saved on one-minute taxi profiles", 18, True)
    text(c, 9, 326, "Positive values favor the first method. A saving of 10% means it used 0.90 times the comparator's time.", 11, color=MUTED)
    gutter, panel_width = 106, 179
    values = [x for result in results.values() for x in result.savings]
    lo = -magnitude(max(5, -min(values, default=0)))
    hi = min(100, magnitude(max(10, max(values, default=0))))
    # Each column shares the same axis and includes equality.
    def pos(group, value):
        return gutter + group * panel_width + 10 + (value-lo) / (hi-lo) * (panel_width-26)
    def row_y(mode_idx, input_idx):
        return 235 - 68*mode_idx - 29*input_idx
    for i, (_, title, comparison) in enumerate(PANELS):
        left = gutter + i * panel_width
        text(c, left+panel_width/2, 299, title, 12, True, align="center")
        text(c, left+panel_width/2, 282.5, comparison, 10, color=MUTED, align="center")
        a, zero, b = pos(i,lo), pos(i,0), pos(i,hi)
        c.setStrokeColor(HexColor(RULE))
        c.setLineWidth(.55)
        c.line(a, 260, b, 260)
        # With extreme one-sided losses the 0 and positive-limit labels can
        # approach each other. Keep zero and suppress any overlapping limit.
        for xx,tick in ((a,lo),(zero,0),(b,hi)):
            c.line(xx,258,xx,262)
            if tick and abs(xx-zero) < 32:
                continue
            label = "0%" if tick == 0 else f"{tick:+g}%"
            text(c, xx, 266, label, 9.7, color=MUTED, align="center")
    for i, (mode, mode_name) in enumerate(MODES):
        y = row_y(i,0)
        text(c, 9, y+8, mode_name, 12, True)
        for j, (inp, inp_name) in enumerate(INPUTS):
            y = row_y(i,j)
            is_primary = mode == "yjit" and inp == "packed"
            text(c, 9, y-6, inp_name, 10.3, color=GAIN if is_primary else MUTED)
            for col,(endpoint,_,_) in enumerate(PANELS):
                result = results[mode,inp,endpoint]
                xs = result.savings
                c.setStrokeColor(HexColor(RULE))
                c.setLineWidth(.55)
                zero = pos(col, 0)
                c.line(zero, y-2, zero, y+7)
                if xs:
                    left, right = pos(col,min(xs)), pos(col,max(xs))
                    c.setStrokeColor(HexColor(INK))
                    c.setLineWidth(1.1)
                    c.line(left, y+2, right, y+2)
                    for v in xs:
                        c.setFillColor(HexColor(GAIN if v>0 else LOSS if v<0 else MUTED))
                        c.circle(pos(col,v), y+2, 2.6, fill=1, stroke=0)
                caption = f"{saved_range(result)}   {result.wins}/32"
                if result.resolved < 32:
                    caption += "*"
                center = gutter+(col+.5)*panel_width
                text(c,center,y-11,caption,10.6,bold=is_primary and col==0,align="center")
        if i < len(MODES)-1:
            c.setStrokeColor(HexColor(RULE))
            c.setLineWidth(.6)
            c.line(9, y-20, WIDTH-9, y-20)
    text(c, 9, 40, "Dots show the four eight-date medians. Labels give their range and the number of faster date/worker pairs.", 10.6, color=MUTED)
    text(c, 9, 24, "Two workers repeat each of eight March and eight September dates. Overlapping dots may coincide.", 10.6, color=MUTED)
    if any(result.resolved < 32 for result in results.values()):
        text(c, 9, 8, "* Some timings were unresolved. Only fully resolved eight-date groups are plotted.", 9.9, color=LOSS)
    c.restoreState()


def png(path, results):
    import pypdfium2 as pdfium
    pdf = BytesIO()
    canvas = Canvas(pdf, pagesize=(WIDTH,HEIGHT), invariant=1)
    draw(canvas, results)
    canvas.save()
    with pdfium.PdfDocument(pdf.getvalue()) as document:
        document[0].render(scale=2.5).to_pil().save(path)


def paper_page(pdf, leaf, new, end):
    from paper_style import para, source, text as paper_text

    study = leaf / "ruby/benchmarks/packed-60"
    results = measurements(study / "summary.csv", study / "decisions.csv")
    primary = results["yjit","packed","extension-independent"]
    interface = results["yjit","packed","same-rank-boundary"]
    legacy = results["yjit","packed","fiddle-legacy"]
    y = new("Ruby runtime follow-up", "Ruby bindings on a one-minute taxi grid")
    y = para(pdf,54,y,504,
        "Each of 16 New York City taxi dates supplied the first 32,768 yellow-cab pickups from 07:00. "
        "March 2019 supplied discovery dates and September supplied confirmation dates. Every timed call returned a "
        "fresh Ruby array of peak loads and phase counts across all 60 origins. Independent physical binning, capacity "
        "and residue calculations agreed on each complete profile.",10.5,14) - 9
    scale = 504/WIDTH
    y -= HEIGHT*scale
    pdf.saveState()
    pdf.translate(54,y)
    pdf.scale(scale,scale)
    draw(pdf,results)
    pdf.restoreState()

    y -= 19
    paper_text(pdf,54,y,"What changed with the binding?",13,"Helvetica-Bold")
    y = para(pdf,54,y-8,504,
        f"The packed YJIT call finished sooner through the C extension on {interface.wins}/32 date/worker pairs. "
        f"The median time savings were {saved_range(interface)} with the same C++ kernel. Against the original "
        f"eight native and four Ruby controls, Fiddle Rank Raster won {legacy.wins}/32 ({saved_range(legacy)}). "
        "Each native call starting from an ordinary Array paid to pack it.", 10.5,14) - 15
    paper_text(pdf,54,y,"Primary test against independent algorithms",13,"Helvetica-Bold")
    leaders = [r["best"] for r in read_table(study / "pairs.csv")
               if (r["mode"],r["representation"],r["endpoint"]) == ("yjit","packed","extension-independent")]
    if len(leaders) != 32:
        raise ValueError("Expected 32 packed YJIT date/worker comparisons")
    leader_text = ("An eight-stream histogram with a scalar prefix sum led all 32 independent comparisons."
                   if set(leaders) == {"ext-explicit8-scalar"} else
                   "The per-date tables identify the fastest independent competitor in every comparison.")
    y = para(pdf,54,y-8,504,
        f"{leader_text} Rank Raster won {primary.wins}/32, with median savings of {saved_range(primary)}. "
        "The release rule required every date faster and at least 10% lower median time in each group of eight. "
        f"{primary.passing}/4 groups passed. Measurements used one Apple M1 Pro running CRuby 4.0.6.",
        10.5,14) - 14
    with (study / "package/replay/summary.csv").open(newline="") as csvfile:
        installed = [r for r in csv.DictReader(csvfile)
                     if (r["mode"], r["representation"], r["endpoint"]) == ("yjit", "packed", "extension-independent")]
    if len(installed) != 4 or len({(r["worker"],r["stage"]) for r in installed}) != 4:
        raise ValueError("Expected four installed-package comparisons")
    ratios = [float(r["median_ratio"]) for r in installed]
    won = sum(int(r["wins"]) for r in installed)
    paper_text(pdf,54,y,"Installed gem on the same dates",13,"Helvetica-Bold")
    y = para(pdf,54,y-8,504,
        f"The locally installed package's public profile method won {won}/32 packed YJIT comparisons. "
        f"Across four fresh processes its ratio to the fastest independent competitor ranged from {min(ratios):.3f} "
        f"to {max(ratios):.3f}. The replay reused the primary dates. "
        "The Ruby implementation remains research-only.",10.5,14) - 10
    source(pdf,54,y,"Study, raw timings and comparator definitions",STUDY_LINK)
    source(pdf,330,y,"Lean proof of the rank profile",PROOF_LINK)
    end()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary",type=Path,default=HERE/"summary.csv")
    parser.add_argument("--decisions",type=Path)
    parser.add_argument("--output",type=Path,default=HERE/"comparison.png")
    args = parser.parse_args()
    decisions = args.decisions or args.summary.with_name("decisions.csv")
    png(args.output,measurements(args.summary,decisions))
