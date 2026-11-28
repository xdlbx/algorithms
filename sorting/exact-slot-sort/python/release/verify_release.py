"""Select qualified ports, read their individual versions, and verify scoped Git tags."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import subprocess
import tomllib
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[4]
LANGUAGES = ("cpp", "java", "python", "ruby", "rust")
NS = "{http://maven.apache.org/POM/4.0.0}"


def algorithms(root):
    groups = (g for g in root.iterdir() if g.is_dir() and not g.name.startswith("."))
    return sorted(p for group in groups for p in group.iterdir()
                  if p.is_dir() and (any(p.glob("*.lean")) or any(p.glob("*.pdf"))
                                     or (p / "python/paper/eligibility.json").is_file()))


AUDIT = "python/paper/eligibility.json"


def qualify(physical, audit):
    value = json.loads(audit)
    listed = value.get("qualified") if isinstance(value, dict) else None
    if not isinstance(listed, list) or not all(isinstance(x, str) and x in LANGUAGES for x in listed):
        raise ValueError("eligibility.json requires a qualified list of supported language names")
    if len(set(listed)) != len(listed) or set(listed) - set(physical):
        raise ValueError(f"duplicate or absent qualified language directory: {listed}, available {physical}")
    return sorted(listed)


def eligible(leaf):
    audit = leaf / AUDIT
    if not audit.is_file() or audit.resolve() != audit:
        raise ValueError(f"missing physical eligibility manifest: {audit}")
    physical = [name for name in LANGUAGES if (leaf / name).is_dir() and not (leaf / name).is_symlink()]
    try:
        return qualify(physical, audit.read_text())
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{leaf.name}: {exc}") from exc


def selected(root, names=None, languages=None):
    leaves = algorithms(root)
    if not leaves:
        raise ValueError(f"no algorithm leaves in {root}")
    unknown = set(names or ()) - {p.name for p in leaves}
    if unknown:
        raise ValueError(f"unknown algorithms: {sorted(unknown)}")
    pairs = []
    for leaf in leaves:
        if names and leaf.name not in names:
            continue
        qualified = eligible(leaf)
        if names and languages and (missing := set(languages) - set(qualified)):
            raise ValueError(f"{leaf.name} does not qualify for {sorted(missing)}")
        pairs.extend((leaf, lang) for lang in qualified if not languages or lang in languages)
    if languages and not pairs:
        raise ValueError("no qualified port matches the selected languages")
    return pairs


def manifest(leaf, lang):
    return leaf / lang / {"cpp": "VERSION.txt", "python": "pyproject.toml", "ruby": leaf.name + ".gemspec",
                          "rust": "Cargo.toml", "java": "pom.xml"}[lang]


def identity(leaf, lang, content):
    if lang in ("rust", "python"):
        package = tomllib.loads(content)["package" if lang == "rust" else "project"]
        name, version = package["name"], package["version"]
    elif lang == "ruby":
        def literal(key):
            m = re.search(r"^\s*\w+\." + key + r"\s*=\s*(['\"])([^'\"]+)\1\s*$", content, re.M)
            if not m:
                raise ValueError(f"expected literal gem {key} in {leaf}")
            return m[2]
        name, version = literal("name"), literal("version")
    elif lang == "java":
        pom = ElementTree.fromstring(content)
        if pom.findtext(NS + "groupId") != "research.algorithms":
            raise ValueError(f"unexpected Maven group in {leaf}")
        name, version = pom.findtext(NS + "artifactId"), pom.findtext(NS + "version")
    else:
        name, version = leaf.name, content.strip()
    if name != leaf.name or not isinstance(version, str) or not re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", version):
        raise ValueError(f"unexpected package identity for {leaf.name}/{lang}: {name} {version}")
    return version


def git(root, *args, check=True):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=check)


@dataclass(frozen=True)
class Port:
    leaf: Path
    language: str
    version: str
    tag: str
    commit: str | None


def tagged_eligibility(root, leaf, commit):
    location = f"{commit}:{leaf.relative_to(root).as_posix()}"
    def tree(path):
        entries = {}
        for line in git(root, "ls-tree", "-z", path).stdout.decode().split("\0"):
            if line:
                obj, name = line.split("\t", 1)
                entries[name] = obj.split()[0]
        return entries
    top = tree(location)
    physical = [name for name in LANGUAGES if top.get(name) == "040000"]
    audit = git(root, "show", location + "/" + AUDIT).stdout
    return qualify(physical, audit)


def verify(leaf, lang, root, require_tag=False, at_head=False, expected_version=None):
    current = eligible(leaf)
    if lang not in current:
        raise ValueError(f"{leaf.name}/{lang} is ineligible")
    path = manifest(leaf, lang)
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"missing physical language manifest: {path}")
    version = identity(leaf, lang, path.read_text())
    audit = json.loads((leaf / AUDIT).read_text())
    if "versions" in audit and audit["versions"].get(lang) != version:
        raise ValueError(f"{leaf.name}/{lang}: manifest version differs from qualification record")
    if expected_version is not None and version != expected_version:
        raise ValueError(f"{leaf.name}/{lang} has version {version}, expected {expected_version}")
    tag = f"{leaf.name}-{lang}-v{version}"
    ref = f"refs/tags/{tag}"
    found = git(root, "show-ref", "--verify", "--quiet", ref, check=False)
    if found.returncode == 1 and not (require_tag or at_head):
        return Port(leaf, lang, version, tag, None)
    if found.returncode:
        raise ValueError(f"cannot resolve required annotated tag {tag}")
    if git(root, "cat-file", "-t", ref).stdout.strip() != b"tag":
        raise ValueError(f"{tag} is a lightweight tag")
    header = git(root, "cat-file", "-p", ref).stdout.decode().split("\n\n", 1)[0].splitlines()
    if "type commit" not in header or f"tag {tag}" not in header:
        raise ValueError(f"{tag} must directly annotate a commit")
    commit = git(root, "rev-parse", ref + "^{commit}").stdout.decode().strip()
    # Each language can remain on its own commit while other ports are changed.
    if lang not in tagged_eligibility(root, leaf, commit):
        raise ValueError(f"{lang} was ineligible at {tag}")
    if git(root, "show", f"{commit}:{path.relative_to(root).as_posix()}").stdout != path.read_bytes():
        raise ValueError(f"manifest differs from {tag} for {lang}")
    if at_head and commit != git(root, "rev-parse", "HEAD").stdout.decode().strip():
        raise ValueError(f"{tag} does not point to HEAD")
    return Port(leaf, lang, version, tag, commit)


def options(parser):
    parser.add_argument("--root", type=Path, default=ROOT, help="repository checkout")
    parser.add_argument("--algorithm", action="append", help="algorithm slug; repeatable")
    parser.add_argument("--language", choices=LANGUAGES, action="append", help="qualified language; repeatable")
    parser.add_argument("--version", help="require this version for every selected port")
    parser.add_argument("--require-tags", action="store_true")
    parser.add_argument("--at-head", action="store_true", help="require each selected annotated tag to name HEAD")


def ports(args):
    root = args.root.resolve()
    return [verify(leaf, lang, root, args.require_tags, args.at_head, args.version)
            for leaf, lang in selected(root, args.algorithm, args.language)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options(parser)
    parser.add_argument("--assets", type=Path, help="also verify selected ZIPs against the sources and tag")
    parser.add_argument("--exact-assets", action="store_true", help="reject extra ZIP files in --assets")
    parser.add_argument("--recompile-java", action="store_true", help="compare any JAR with a fresh javac build")
    args = parser.parse_args()
    if args.recompile_java and not args.assets:
        parser.error("--recompile-java requires --assets")
    chosen = ports(args)
    if args.exact_assets and not args.assets:
        parser.error("--exact-assets requires --assets")
    if args.assets:
        from build_bundles import verify_archive
        for port in chosen:
            verify_archive(args.assets / (port.tag + ".zip"), port, args.root.resolve(), args.recompile_java)
        if args.exact_assets:
            available = {p.name for p in args.assets.glob("*.zip")}
            expected = {p.tag + ".zip" for p in chosen}
            if available != expected:
                raise ValueError(f"asset set difference: {sorted(available ^ expected)}")
    for port in chosen:
        print(f"{port.tag} {port.commit or 'tag pending'}")
    print(f"{len(chosen)} qualified language releases")


if __name__ == "__main__":
    main()
