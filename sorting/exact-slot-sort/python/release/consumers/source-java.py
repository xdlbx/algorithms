"""Build external JVM projects from the actual Maven and Gradle recipes in each Java guide."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[5]


def run(args, cwd):
    return subprocess.run(args, cwd=cwd, check=True, text=True, stdout=subprocess.PIPE).stdout.strip()


def consumer(algorithm, category, symbol):
    if category == "sorting":
        body = f"""long[] keys = {{-1L, 0L, 3L, 1L}};
        {symbol}.sort(keys);
        if (!java.util.Arrays.equals(keys, new long[]{{0, 1, 3, -1L}})) throw new AssertionError();"""
    elif algorithm.endswith("-profile"):
        body = f"""long[] profile = {symbol}.profile(new long[]{{0, 0, 1, 3}}, 3);
        if (!java.util.Arrays.equals(profile, new long[]{{2, 1, 3, 2}})) throw new AssertionError();"""
    else:
        body = f"""if ({symbol}.count(new long[]{{0}}, 3, 1) != 3 ||
            {symbol}.count(new long[]{{0, 0}}, 3, 1) != 0) throw new AssertionError();"""
    return f"""import research.algorithms.{category}.{symbol};
class Consumer {{
    public static void main(String[] args) {{
        {body}
        System.out.println("Verified {symbol}");
    }}
}}
"""


def verify(guide, parent, args):
    study = guide.parents[1]
    slug, category = study.name, study.parent.name
    snippet = guide.read_text().split("### Install from GitHub\n", 1)[1].split("## Local package usage", 1)[0]
    maven_code, = re.findall(r"~~~xml\n(.*?)\n~~~", snippet, re.S)
    gradle_code, = re.findall(r"~~~groovy\n(.*?)\n~~~", snippet, re.S)
    pin, symbol = re.search(r"raw\.githubusercontent\.com/xdlbx/algorithms/([0-9a-f]{40})/[^\"]+/([A-Za-z]+)\.java", maven_code).groups()
    source = subprocess.check_output(["git", "show", f"{pin}:{category}/{slug}/java/{symbol}.java"], cwd=ROOT)
    digest = sha256(source).hexdigest()
    if digest not in maven_code or pin not in gradle_code:
        raise ValueError(f"{slug}: revisions or source hash disagree")
    project = parent / slug
    src = project / "src/main/java"
    src.mkdir(parents=True)
    (src / "Consumer.java").write_text(consumer(slug, category, symbol))
    (project / "pom.xml").write_text(
        f"<project><modelVersion>4.0.0</modelVersion><groupId>example</groupId><artifactId>{slug}</artifactId>"
        f"<version>1</version><build><plugins>{maven_code}<plugin><groupId>org.apache.maven.plugins</groupId>"
        "<artifactId>maven-compiler-plugin</artifactId><version>3.14.1</version><configuration><release>17</release>"
        "</configuration></plugin></plugins></build></project>\n")
    (project / "build.gradle").write_text("plugins { id 'java' }\n" + gradle_code + "\n")
    (project / "settings.gradle").write_text(f"rootProject.name = '{slug}'\n")
    for command, classes, sources in [
        ([args.maven, "-B", "-q", "clean", "compile"], "target/classes", "target/generated-sources/github"),
        ([args.gradle, "--console=plain", "--quiet", "clean", "compileJava"], "build/classes/java/main", "build/generated/sources/github")
    ]:
        run(command, project)
        resolved, = (project / sources).rglob(symbol + ".java")
        if sha256(resolved.read_bytes()).hexdigest() != digest:
            raise ValueError(f"{slug}: fetched source differs from Git")
        if run(["java", "-cp", classes, "Consumer"], project) != f"Verified {symbol}":
            raise ValueError(f"{slug}: public call failed")
    return {"algorithm": slug, "source_revision": pin, "file": symbol + ".java", "sha256": digest,
            "maven_compile_and_run": "passed", "gradle_compile_and_run": "passed"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--maven", default="mvn")
    parser.add_argument("--gradle", default="gradle")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="algorithm-java-consumers-") as work:
        temp = Path(work)
        versions = {"java": run(["java", "--version"], temp).splitlines()[0],
                    "maven": re.sub(r"\x1b\[[0-9;]*m", "", run([args.maven, "--version"], temp)).splitlines()[0].split(" (")[0],
                    "gradle": re.search(r"^Gradle ([\d.]+)$", run([args.gradle, "--version"], temp), re.M)[1]}
        rows = [verify(p, temp, args) for p in sorted(ROOT.glob("*/*/java/README.md"))]
    report = json.dumps({"schema": 1, "scope": "fresh application project per algorithm, compiled and executed with each build tool",
                         "versions": versions, "results": rows}, indent=2) + "\n"
    if args.output:
        args.output.write_text(report)
    print(f"{len(rows)} Maven and {len(rows)} Gradle external Java consumers passed.")


if __name__ == "__main__":
    main()
