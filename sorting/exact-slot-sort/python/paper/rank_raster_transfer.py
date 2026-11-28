"""Build the hardware and input-density figure from the three paired studies."""
from collections import defaultdict
import csv
from PIL import Image, ImageDraw

CASES = (
    ("apple-yellow", "M1 Pro  /  yellow taxi"),
    ("apple-green", "M1 Pro  /  green taxi"),
    ("amd-yellow", "AMD EPYC  /  yellow taxi"),
    ("intel-yellow", "Intel Xeon  /  yellow taxi"),
)


def records(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def transfer_rows(leaf):
    paper = leaf / "python/paper"
    benchmarks = leaf / "python/benchmarks"
    data = defaultdict(list)
    eligible = {"rust": 60, "cpp": 300}
    for r in records(paper / "comparisons.csv"):
        language = r["language"]
        last_study = "literal-" if language == "rust" else "package-"
        if (eligible.get(language) == int(r["width"]) and r["comparison"] == "independent"
                and r["worker"].startswith(last_study)):
            data[(language, "apple-yellow")].append((float(r["fraction"]), int(r["wins"]), int(r["groups"])))
    green = benchmarks / "green-taxi-transfer"
    for language, trial in (("cpp", green), ("rust", green / "explicit-rust")):
        for r in records(trial / "results/summary.csv"):
            if r["panel"] == "independent" and r["language"] == language:
                data[(language, "apple-green")].append((float(r["median_paired_ratio"]), int(r["wins"]), int(r["dates"])))
    for r in records(benchmarks / "linux-x86/summary.csv"):
        case = {"A": "amd-yellow", "B": "intel-yellow"}[r["worker"]]
        data[(r["language"], case)].append((float(r["median_fraction"]), int(r["wins"]), int(r["dates"])))
    assert set(data) == {(language, case) for language in eligible for case, _ in CASES}
    output = []
    for language in ("cpp", "rust"):
        for case, title in CASES:
            measurements = data[language, case]
            assert len(measurements) == (4 if case.startswith("apple") else 2)
            effects = [100 * (1 - ratio) for ratio, _, _ in measurements]
            wins = sum(w for _, w, _ in measurements)
            pairs = sum(n for _, _, n in measurements)
            output.append((language, title, min(effects), max(effects), wins, pairs))
    return output


def build(leaf, font):
    rows = transfer_rows(leaf)
    paper = leaf / "python/paper"
    with (paper / "transfer-comparison.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("language", "cpu_and_data", "min_median_time_reduction_percent",
                         "max_median_time_reduction_percent", "wins", "date_worker_pairs"))
        writer.writerows(rows)
    image = Image.new("RGB", (1210, 685), "white")
    draw = ImageDraw.Draw(image)
    ink, muted, grid = "#17303a", "#4e656e", "#d9e5e5"
    draw.text((30,20), "Where Rank Raster saves time", font=font(37, True), fill=ink)
    draw.text((31,76), "Paired median elapsed-time reduction versus the fastest independent control on each date",
              font=font(22), fill=muted)
    left, right = 325, 857
    def x(value):
        return left + (value + 60) / 100 * (right-left)
    for tick in (-60, -40, -20, 0, 10, 20, 40):
        color = "#83989a" if tick in (0, 10) else grid
        draw.line((x(tick), 153, x(tick), 580), fill=color, width=2 if tick==0 else 1)
        draw.text((x(tick), 129), f"{tick:+d}%" if tick else "0%", anchor="mm", font=font(16), fill=muted)
    draw.text((965,129), "Median change", anchor="mm", font=font(16, True), fill=ink)
    draw.text((1130,129), "Faster pairs", anchor="mm", font=font(16, True), fill=ink)
    for i, (lang,title,lower,upper,wins,total) in enumerate(rows):
        group, index = divmod(i, 4)
        top = 162 + group*219
        if index == 0:
            draw.text((31,top), "C++    300-second bins" if lang == "cpp" else "Rust    60-second bins",
                      font=font(22,True), fill=ink)
        y = top + 53 + index*42
        draw.text((40,y), title, anchor="lm", font=font(18), fill=ink)
        color = "#08786e" if lower >= 0 else "#ad572a"
        draw.line((x(lower),y,x(upper),y), fill=color, width=7)
        for endpoint in (lower,upper):
            pos=x(endpoint)
            draw.ellipse((pos-5,y-5,pos+5,y+5),fill=color)
        lo, hi = f"{lower:+.1f}", f"{upper:+.1f}"
        change = f"{lo}%" if lo == hi else f"{lo} to {hi}%"
        draw.text((965,y), change, anchor="mm", font=font(17,True), fill=ink)
        draw.text((1130,y), f"{wins}/{total}", anchor="mm", font=font(18), fill=ink)
    draw.text((31,608),"Positive values mean less time. The range spans month/worker medians. Each comparison uses a complete output.",
              font=font(17), fill=muted)
    draw.text((31,641),"Yellow taxis supplied 32,768 events per date and green taxis supplied 4,096. The x86 runs reuse the yellow-taxi dates.",
              font=font(17), fill=muted)
    dest = paper / "transfer-comparison.png"
    image.save(dest)
    return dest
