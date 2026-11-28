"""Publish local SVG shields and verify the checked Lean source receipt.

After a deliberate proof update: python3 build.py record
To check the sources with Lean: python3 build.py verify
To check the pinned files, receipt and artwork without Lean: python3 build.py verify --hash-only
The toolchain is Lean 4.36.0. Pass --lean /path/to/lean to select the executable.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
RECEIPT = HERE / "lean-receipt.json"
VERSION = "4.36.0"
COMMIT = "611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9"
FLAGS = ["-DwarningAsError=true"]
CORE_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
BADGES = {
    "cc0-1.0.svg": ("project license", "CC0-1.0", 91, 59, "#515b62",
                    "Original project material is dedicated under CC0 1.0 Universal. Third-party material retains its own terms."),
    "lean-4.36.0.svg": ("Lean 4.36.0", "checked", 82, 61, "#28714e",
                        "The mathematical Lean files listed in the receipt passed Lean with warnings treated as errors."),
    "research-source.svg": ("speed", "no qualifying win", 45, 111, "#875719",
                            "This research implementation missed the performance release criterion. Read the measured workload and the faster alternatives."),
    "native-platforms.svg": ("source tests", "6 platforms", 80, 74, "#466168",
                             "Read the measured source-test outcome for this algorithm on each native operating system and CPU."),
    "scoped-release.svg": ("speed", "scoped release", 45, 94, "#246480",
                           "A release is available for the language and workload scope documented on the linked page."),
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def svg(left, right, lw, rw, color, description):
    width = lw + rw
    label = f"{left}: {right}"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="20" viewBox="0 0 {width} 20" role="img" aria-labelledby="title desc">
  <title id="title">{escape(label)}</title>
  <desc id="desc">{escape(description)}</desc>
  <defs><clipPath id="ends"><rect width="{width}" height="20" rx="3"/></clipPath></defs>
  <g clip-path="url(#ends)">
    <rect width="{lw}" height="20" fill="#3e494f"/>
    <rect x="{lw}" width="{rw}" height="20" fill="{color}"/>
  </g>
  <g text-anchor="middle" fill="#fff" font-family="Verdana,DejaVu Sans,Arial,sans-serif" font-size="11">
    <text x="{lw/2:g}" y="14">{escape(left)}</text>
    <text x="{lw+rw/2:g}" y="14">{escape(right)}</text>
  </g>
</svg>
'''.encode("utf-8")


def inventory():
    # Include supplemental Lean documents nested under a study as well as each
    # canonical algorithm file. A new or removed document invalidates the pin.
    study_roots = {p.parent for p in ROOT.glob("*/*/*.lean")}
    proofs = {p for leaf in study_roots for p in leaf.rglob("*.lean") if p.is_file()}
    proofs.add(ROOT / "prioritization/research-queue/verification/QueueRank.lean")
    files = sorted(p.relative_to(ROOT).as_posix() for p in proofs)
    require(bool(files), "no Lean proofs discovered")
    return files


def role(path):
    if path.startswith("prioritization/"):
        return "queue-policy"
    return "algorithm" if len(Path(path).parts) == 3 else "supplement"


def toolchain(executable):
    result = subprocess.run([executable, "--version"], cwd=ROOT, text=True,
                            capture_output=True, check=True).stdout.strip()
    match = re.fullmatch(r"Lean \(version ([^,]+), ([^,]+), commit ([0-9a-f]+), ([^)]+)\)", result)
    require(match is not None, f"unrecognized Lean version string: {result}")
    version, platform, commit, build = match.groups()
    require((version, commit) == (VERSION, COMMIT), f"requires Lean {VERSION} at {COMMIT}; saw {result}")
    return {"version": version, "commit": commit, "platform": platform, "build": build}


def audit_names(transcript, data):
    lines = "\n".join(transcript)
    pattern = r"'([^']+)' (?:depends on axioms:\s*\[([^\]]*)\]|does not depend on any axioms)"
    matches = list(re.finditer(pattern, lines))
    expected = re.findall(rb"^#print\s+axioms\s+(\S+)\s*$", data, re.MULTILINE)
    require(expected and len(matches) == len(expected), "incomplete #print axioms transcript")
    for entry, declaration in zip(matches, expected):
        name = declaration.decode()
        require(entry[1] == name or entry[1].endswith("." + name), f"wrong audited declaration {entry[1]}")
        axioms = {x.strip() for x in (entry[2] or "").split(",") if x.strip()}
        require(axioms <= CORE_AXIOMS, f"unexpected axioms in {entry[1]}: {axioms - CORE_AXIOMS}")
    return len(matches)


def run_one(executable, path):
    data = (ROOT / path).read_bytes()
    proc = subprocess.run([executable, *FLAGS, path], cwd=ROOT, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    require(proc.returncode == 0, f"Lean failed for {path}\n{proc.stdout}")
    lines = proc.stdout.splitlines()
    return {"path": path, "role": role(path), "sha256": digest(data), "exit_code": proc.returncode,
            "axiom_queries": audit_names(lines, data), "lean_output": lines}


def validate_receipt(receipt, files):
    require(receipt.get("schema") == 1 and receipt["flags"] == FLAGS, "unexpected receipt schema or flags")
    tool = receipt["toolchain"]
    require((tool["version"], tool["commit"]) == (VERSION, COMMIT), "wrong toolchain pin")
    require([row["path"] for row in receipt["files"]] == files, "proof inventory has changed")
    for row in receipt["files"]:
        path = row["path"]
        data = (ROOT / path).read_bytes()
        require(row["role"] == role(path), f"wrong scope: {path}")
        require(row["sha256"] == digest(data), f"source digest changed: {path}")
        require(type(row["exit_code"]) is int and row["exit_code"] == 0, f"failed receipt: {path}")
        require(audit_names(row["lean_output"], data) == row["axiom_queries"], f"invalid audit: {path}")


def replace_file(path, data):
    # Publish only complete files, after all Lean processes have succeeded.
    with tempfile.NamedTemporaryFile(dir=HERE, delete=False) as temp:
        tmp_path = Path(temp.name)
        try:
            temp.write(data)
        except BaseException:
            tmp_path.unlink(missing_ok=True)
            raise
    try:
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, path)
    finally:
        tmp_path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["record", "verify"])
    parser.add_argument("--lean", default="lean", help="path to the official Lean 4.36.0 executable")
    parser.add_argument("--hash-only", action="store_true", help="verify saved evidence and SVG bytes without running Lean")
    opts = parser.parse_args()
    if opts.hash_only and opts.action != "verify":
        parser.error("--hash-only can only verify an existing receipt")
    require("CC0 1.0 Universal" in (ROOT / "LICENSE").read_text(), "the project license is no longer CC0 1.0")
    images = {name: svg(*spec) for name, spec in BADGES.items()}
    files = inventory()
    if opts.action == "record":
        info = toolchain(opts.lean)
        receipt = {"schema": 1, "toolchain": info, "flags": FLAGS,
                   "files": [run_one(opts.lean, path) for path in files]}
        validate_receipt(receipt, files)
        replace_file(RECEIPT, (json.dumps(receipt, indent=2, ensure_ascii=False) + "\n").encode())
        for name, data in images.items():
            replace_file(HERE / name, data)
    else:
        receipt = json.loads(RECEIPT.read_text())
        validate_receipt(receipt, files)
        for name, data in images.items():
            require((HERE / name).read_bytes() == data, f"badge bytes changed: {name}")
        if not opts.hash_only:
            toolchain(opts.lean)
            for row in receipt["files"]:
                require(run_one(opts.lean, row["path"]) == row, f"Lean output differs for {row['path']}")
    total = sum(row["axiom_queries"] for row in receipt["files"])
    mode = "Hashes and stored receipt" if opts.hash_only else "Lean"
    print(f"{mode} verified for {len(files)} files and {total} axiom queries.")


if __name__ == "__main__":
    main()
