"""Plot each worker's raw median time change against its fastest paired control."""
import json
from pathlib import Path

from reportlab.graphics import renderSVG
from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib.colors import HexColor

root = Path(__file__).resolve().parent / "replication"
canvas = Drawing(680, 230)
ink, muted = HexColor("#17313d"), HexColor("#486271")
march, october = HexColor("#08755c"), HexColor("#a54728")
canvas.add(Rect(0, 0, 680, 230, fillColor=HexColor("#ffffff"), strokeColor=None))


def label(x, y, value, size=11, color=ink, bold=False, anchor="start"):
    canvas.add(String(x, y, value, fontName="Helvetica-Bold" if bold else "Helvetica",
                      fontSize=size, fillColor=color, textAnchor=anchor))


def axis(percent):
    return 425 + 18 * percent


label(18, 205, "Time change against the fastest control in each paired round", 17, bold=True)
label(18, 185, "Apple M1 Pro  |  4,096 events per call  |  Negative values mean less time", 11, muted)
for x, color, name in [(18, march, "March discovery"), (130, october, "October confirmation")]:
    canvas.add(Rect(x, 163, 10, 8, fillColor=color, strokeColor=None))
    label(x + 15, 162, name, 10, muted)
for tick in (-10, -5, 0, 5, 10):
    x = axis(tick)
    canvas.add(Line(x, 28, x, 150, strokeColor=ink if tick == 0 else HexColor("#d5dfe1")))
    label(x, 13, f"{tick}%", 10, muted, anchor="middle")
hours = [json.loads((root / f"{phase}-summary.json").read_text())["workers"]
         for phase in ("march", "october")]
for row, (first, second) in enumerate(zip(*hours)):
    assert first["yjit"] == second["yjit"]
    y = 139 - row * 30
    label(18, y - 1, f"YJIT {'on' if first['yjit'] else 'off'}, worker {row % 2 + 1}")
    for worker, color in [(first, march), (second, october)]:
        percent = 100 * (worker["median_ratio"] - 1)
        x = axis(percent)
        canvas.add(Rect(min(x, axis(0)), y - 3, abs(x - axis(0)), 7,
                        fillColor=color, strokeColor=None))
        label(x - 5 if percent < 0 else x + 5, y - 3, f"{percent:+.1f}%", 10, color,
              anchor="end" if percent < 0 else "start")
renderSVG.drawToFile(canvas, str(root / "comparison.svg"))
