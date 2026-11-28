"""Check four language manifests and optional per-algorithm annotated Git tags."""
import argparse
from pathlib import Path
import re
import subprocess
import tomllib
from xml.etree import ElementTree

ROOT=Path(__file__).resolve().parents[4]


def algorithms(root=ROOT):
    paths=sorted((*root.glob("sorting/*/python/pyproject.toml"),*root.glob("intervals/*/python/pyproject.toml")))
    return [p.parents[1] for p in paths]


def git(root,*args,check=True):
    return subprocess.run(["git","-C",str(root),*args],check=check,capture_output=True,text=True)


def identities(leaf,read):
    py=tomllib.loads(read(leaf/"python/pyproject.toml"))["project"]
    rust=tomllib.loads(read(leaf/"rust/Cargo.toml"))["package"]
    gem=read(leaf/"ruby"/f"{leaf.name}.gemspec")
    def ruby_literal(key):
        match=re.search(r"^\s*\w+\."+key+r"\s*=\s*(['\"])([^'\"]+)\1\s*$",gem,re.M)
        if not match:
            raise ValueError(f"expected a literal gem {key} in {leaf}")
        return match[2]
    pom=ElementTree.fromstring(read(leaf/"java/pom.xml"))
    ns="{http://maven.apache.org/POM/4.0.0}"
    if pom.findtext(ns+"groupId")!="research.algorithms":
        raise ValueError(f"unexpected Maven group for {leaf}")
    return {"python":(py["name"],py["version"]), "ruby":(ruby_literal("name"),ruby_literal("version")),
            "rust":(rust["name"],rust["version"]), "java":(pom.findtext(ns+"artifactId"),pom.findtext(ns+"version"))}


def verify(leaf,root=ROOT,require_tag=False,at_head=False,expected_version=None):
    current=identities(leaf,lambda p:p.read_text())
    expected=current["python"]
    if expected[0]!=leaf.name or any(v!=expected for v in current.values()):
        raise ValueError(f"package IDs or versions disagree for {leaf.name}: {current}")
    version=expected[1]
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+",version) or (expected_version and version!=expected_version):
        raise ValueError(f"unexpected release version {leaf.name} {version}")
    tag=f"{leaf.name}-v{version}"
    ref=f"refs/tags/{tag}"
    exists=git(root,"show-ref","--verify","--quiet",ref,check=False).returncode==0
    if not exists:
        if require_tag or at_head:raise ValueError(f"annotated tag missing: {tag}")
        return version,tag,None
    if git(root,"cat-file","-t",ref).stdout.strip()!="tag":
        raise ValueError(f"{tag} is a lightweight tag")
    header=git(root,"cat-file","-p",ref).stdout.split("\n\n",1)[0].splitlines()
    if "type commit" not in header or f"tag {tag}" not in header:
        raise ValueError(f"{tag} must be an annotated tag directly on a commit")
    commit=git(root,"rev-parse",ref+"^{commit}").stdout.strip()
    saved=identities(leaf,lambda p:git(root,"show",f"{commit}:{p.relative_to(root).as_posix()}").stdout)
    if saved!=current:raise ValueError(f"manifest identities at {tag} differ from working tree")
    if at_head and commit!=git(root,"rev-parse","HEAD").stdout.strip():
        raise ValueError(f"{tag} does not point to HEAD")
    return version,tag,commit


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--algorithm",action="append",help="folder slug; default all algorithms")
    p.add_argument("--version",help="require an exact semantic version")
    p.add_argument("--require-tags",action="store_true")
    p.add_argument("--at-head",action="store_true",help="also require each reported tag to name HEAD")
    args=p.parse_args()
    root=args.root.resolve()
    leaves=algorithms(root)
    if not leaves:raise ValueError("no algorithm manifests found")
    requested=set(args.algorithm or (p.name for p in leaves))
    if requested-{p.name for p in leaves}:raise ValueError("unknown algorithm")
    for leaf in leaves:
        if leaf.name in requested:
            version,tag,commit=verify(leaf,root,args.require_tags,args.at_head,args.version)
            print(f"{leaf.relative_to(root)} {version}: {tag} ({commit or 'tag pending'})")


if __name__=="__main__":
    main()
