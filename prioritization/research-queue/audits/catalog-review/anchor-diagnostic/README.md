# One remainder for narrow Java phase masks

**Development result, closed.** For the two previously observed UCI meter months, the one-remainder loop lost to its matched two-remainder implementation on each worker/month median. The fastest control used the numeric literal 61 and two independent remainders. The study retained both its timing advantage and the uncertainty about whether a real application would expose a constant divisor. Fresh cohorts stayed sealed. [Plan](PLAN.md) · [Source](AnchorDiagnostic.java) · [Worker A](931071.csv) · [Worker B](991429.csv)

## Reproduce

The timing host used Apple M1 Pro, macOS and Amazon Corretto OpenJDK 25.0.5.1+2-LTS. Raw batch times are elapsed nanoseconds. Each worker used two warmup rounds and seven measured rounds. Every measured batch accumulated at least 5 ms, and every return was checked. Regenerating the summaries requires only Python 3. Run the following from the repository root, with the indicated Corretto JDK in PATH.

```sh
repo=$(pwd)
bench="$repo/prioritization/research-queue/audits/catalog-review/anchor-diagnostic"
scratch=$(mktemp -d)
mkdir -p "$scratch/classes" "$scratch/fixtures"
(cd "$bench" && shasum -a 256 -c frozen.sha256 && python3 -B summarize.py)
java -version
javac -version
javac -d "$scratch/classes" \
  "$repo/intervals/phase-window-counter/java/PhaseWindowCounter.java" \
  "$repo/intervals/phase-window-counter/java/PhaseBench.java" \
  "$repo/intervals/anchor-mask-counter/java/AnchorMaskCounter.java" \
  "$repo/intervals/anchor-mask-counter/java/benchmarks/AnchorBench.java" \
  "$repo/intervals/anchor-mask-counter/java/benchmarks/Projected.java" \
  "$repo/intervals/phase-window-counter/python/benchmarks/public-workloads/controls/EarlyProof.java" \
  "$bench/AnchorDiagnostic.java"
```

Place the original UCI ZIP at `$scratch/household.zip`. This extraction visits the two development months and writes only their first 256 readings at or above 3 kW. The Java harness checks the fixture digests before timing. [UCI download](https://archive.ics.uci.edu/static/public/235/individual+household+electric+power+consumption.zip)

```sh
python3 - "$scratch/household.zip" "$scratch/fixtures" <<'PY'
import hashlib, struct, sys, zipfile
from datetime import datetime
from pathlib import Path
archive, out = map(Path, sys.argv[1:])
assert hashlib.sha256(archive.read_bytes()).hexdigest() == "9f84b46ade8a2d8e1286ec4b2b6c2987a45a755c59f263be3b3b3d10dfbda3ff"
months = {"01": [], "02": []}
with zipfile.ZipFile(archive) as z, z.open("household_power_consumption.txt") as stream:
    next(stream)
    for row in stream:
        date, clock, power = row.split(b";", 3)[:3]
        day, month, year = map(int, date.split(b"/"))
        target = months.get(f"{month:02}")
        if year != 2009 or target is None or len(target) == 256 or power in (b"?", b"") or float(power) < 3:
            continue
        hour, minute, second = map(int, clock.split(b":"))
        target.append(int((datetime(year, month, day, hour, minute, second) - datetime(1970, 1, 1)).total_seconds()))
        if all(len(v) == 256 for v in months.values()):
            break
for month, values in months.items():
    (out / f"2009-{month}.u64le").write_bytes(struct.pack("<256Q", *values))
PY
lock="$repo/sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py"
python3 "$lock" java -Xms512m -Xmx512m -cp "$scratch/classes" AnchorDiagnostic \
  "$scratch/fixtures" 931071 61 > "$scratch/931071.csv"
python3 "$lock" java -Xms512m -Xmx512m -cp "$scratch/classes" AnchorDiagnostic \
  "$scratch/fixtures" 991429 61 > "$scratch/991429.csv"
cp "$bench/summarize.py" "$scratch/"
python3 -B "$scratch/summarize.py"
```

The preserved inputs are source-digest verified, and the published plan and benchmark source both match their pre-timing SHA-256. The companion Lean check proves the endpoint identity for all mathematical nonnegative x and d with 0 ≤ d < w and 0 < w. The narrow Java route bounds both addends below 64, preventing word overflow. Clock noise, JIT compilation and the shared host affect these diagnostics. No probability distribution for new months is implied. [Formal and executable replay](../replay.py) · [Frozen digests](frozen.sha256)

Renew the hypothesis only after identifying a workload with a fixed reporting grid and isolating the advantage of the two-remainder control against equally specialized competitors. The January and February observations remain development data.
