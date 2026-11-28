"""Extract address instructions from the actual AArch64 scatter specializations."""

import csv
from pathlib import Path
import re
import sys


def main():
    build, output = map(Path, sys.argv[1:])
    snippets = []
    with (output / "assembly-counts.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("profile", "scatter", "udiv", "umulh", "msub", "cmp", "cinc"))
        for path in sorted(build.glob("O*-*.s")):
            seen = set()
            for block in path.read_text().split("; -- End function"):
                hit = re.search(r"^(__\w*scatter_pairs\w*):", block, re.M)
                if not hit:
                    continue
                symbol = hit[1]
                if "mean_width_pair_sort" in symbol:
                    name = "mean-divide"
                elif "lower_sort" in symbol:
                    name = "mean-lower"
                elif "certified_sort" in symbol:
                    name = (
                        "certified-upper"
                        if "EUlyE0_" in symbol
                        else (
                            "certified-lower"
                            if "EUlyE1_" in symbol
                            else "certified-identity"
                        )
                    )
                else:
                    continue
                after = block[hit.end() :]
                load = re.search(r"^\s*ldrb\s+[^\n]+", after, re.M)
                if not load:
                    raise ValueError(symbol)
                labels = list(
                    re.finditer(
                        r"^LBB[^\n]*This Inner Loop Header[^\n]*",
                        after[: load.start()],
                        re.M,
                    )
                )
                snippet = after[labels[-1].start() : load.end()].strip()
                opcodes = re.findall(r"^\s*(\w+)\s+", snippet, re.M)
                writer.writerow(
                    (
                        path.stem,
                        name,
                        *(
                            opcodes.count(op)
                            for op in ("udiv", "umulh", "msub", "cmp", "cinc")
                        ),
                    )
                )
                snippets.append("; " + path.stem + " / " + name + "\n" + snippet)
                seen.add(name)
            if len(seen) != 5:
                raise ValueError(f"unrecognized scatter specialization: {path}, {seen}")
    (output / "assembly-excerpts.s").write_text("\n\n".join(snippets) + "\n")


if __name__ == "__main__":
    main()
