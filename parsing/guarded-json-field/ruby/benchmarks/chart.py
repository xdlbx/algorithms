"""Plot the paired result of each independent discovery worker (ReportLab)."""
import json
from pathlib import Path
from reportlab.graphics import renderSVG
from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib.colors import HexColor

root = Path(__file__).resolve().parent
d = Drawing(670, 235)
ink, gray = HexColor("#172a3b"), HexColor("#496071")
original, refined = HexColor("#44748a"), HexColor("#155947")
d.add(Rect(0,0,670,235,fillColor=HexColor("#ffffff"),strokeColor=None))
def label(x,y,s,size=12,color=ink,bold=False):
    d.add(String(x,y,s,fontName="Helvetica-Bold" if bold else "Helvetica",fontSize=size,fillColor=color))
def x(pct): return 171 + 39.5*pct
label(16,210,"Time saved against the fastest control in each paired round",17,bold=True)
label(16,189,"Apple M1 Pro  |  4,096 events per call  |  February discovery",11,gray)
for tick in range(0,11,2):
    d.add(Line(x(tick),43,x(tick),160,strokeColor=HexColor("#d5dfe1")))
    label(x(tick)-6,26,f"{tick}%",10,gray)
for i,(name,col) in enumerate([("Original",original),("ARM64 refinement",refined)]):
    xx = 16 + 101*i
    d.add(Rect(xx,166,11,7,fillColor=col,strokeColor=None))
    label(xx+16,165,name,10,gray)
tables = [json.loads((root/f"{f}-summary.json").read_text())["workers"] for f in ("discovery","refinement")]
for j,(a,b) in enumerate(zip(*tables)):
    assert a["yjit"] == b["yjit"] and (a["seed"]%10) == (b["seed"]%10)
    y = 145-j*29
    label(16,y-1,f"{'YJIT on' if a['yjit'] else 'YJIT off'}, worker {j%2+1}",12)
    for w,col,dy in ((a,original,3),(b,refined,-6)):
        pct = 100.0*(1-w["median_ratio"])
        d.add(Rect(x(0),y+dy,x(pct)-x(0),6,fillColor=col,strokeColor=None))
        label(x(pct)+5,y+dy-1,f"{pct:.1f}%",9,col)
label(16,7,"The published discovery protocols required 10% less time in each worker.",10,gray)
renderSVG.drawToFile(d, str(root/"comparison.svg"))
