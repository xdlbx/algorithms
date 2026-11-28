"""Publish a verified private migration; reruns must agree with all prior assets."""
import hashlib
import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

queue = Path(__file__).resolve().parent
plan = json.loads((queue/"manifest.json").read_text())
repo = os.environ["GITHUB_REPOSITORY"]
if repo != "xdlbx/algorithms":
    raise ValueError(repo)

def api(route, method="GET", missing=False):
    url = f"https://api.github.com/repos/{repo}{route}"
    request = urllib.request.Request(url, method=method, headers={
        "Authorization":"Bearer "+os.environ["GH_TOKEN"],
        "Accept":"application/vnd.github+json", "X-GitHub-Api-Version":"2022-11-28"})
    try:
        with urllib.request.urlopen(request) as response:
            body = response.read()
    except urllib.error.HTTPError as exc:
        if missing and exc.code == 404:
            return None
        raise
    return json.loads(body) if body else None

def git(*args):
    return subprocess.check_output(["git",*args],text=True).strip()

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

if not api("")["private"]:
    raise ValueError("A private repository is required")
commit = plan["commit"]
if git("rev-parse", "origin/main") != commit:
    raise ValueError("main changed; reconcile the publication plan")
newtags = set()
for name in git("ls-tree","-r","--name-only",commit).splitlines():
    if name.endswith("/python/paper/eligibility.json"):
        meta = json.loads(git("show", f"{commit}:{name}"))
        for lang in meta["qualified"]:
            slug = name.split("/")[1]
            newtags.add(f"{slug}-{lang}-v{meta['versions'][lang]}")
requested = set(plan["releases"])
if not requested or requested - newtags or (plan.get("migration") and requested != newtags):
    raise ValueError("queue disagrees with the approved language manifests")
for tag, data in plan["releases"].items():
    if not re.fullmatch(r"[a-z0-9-]+-v[0-9]+\.[0-9]+\.[0-9]+",tag):
        raise ValueError(tag)
    if git("cat-file","-t",f"refs/tags/{tag}") != "tag" or git("rev-parse",f"refs/tags/{tag}^{{commit}}") != commit:
        raise ValueError(f"unverified tag {tag}")
    if digest(queue/"assets"/(tag+".zip")) != data["sha256"]:
        raise ValueError(f"unverified asset {tag}")

def verify(tag, data):
    r = api("/releases/tags/"+tag)
    assets = r["assets"]
    if r["draft"] or r["prerelease"] or len(assets) != 1 or assets[0]["name"] != tag + ".zip":
        raise ValueError("unexpected Release state: "+tag)
    asset = assets[0]
    if asset["size"] != (queue/"assets"/asset["name"]).stat().st_size or asset["digest"] != "sha256:"+data["sha256"]:
        raise ValueError("release checksum mismatch: "+tag)
    return {"id":r["id"],"url":r["html_url"],"asset":asset["name"],"sha256":data["sha256"]}

receipts = {}
for tag, data in sorted(plan["releases"].items()):
    if api("/releases/tags/"+tag, missing=True) is None:
        subprocess.run(["gh","release","create",tag,str(queue/"assets"/(tag+".zip")),
                        "--repo",repo,"--verify-tag","--latest=false","--title",data["title"],
                        "--notes-file",str(queue/"notes"/(tag+".md"))],check=True)
    receipts[tag] = verify(tag,data)

# Withdraw exactly the seven prelaunch tags recorded in the audit.
removed = []
if plan.get("legacy") and not plan.get("migration"):
    raise ValueError("historical withdrawals require an explicit migration")
for tag, oid in plan.get("legacy", {}).items():
    if not re.fullmatch("[a-z-]+-v0[.]1[.]0",tag) or tag in newtags:
        raise ValueError(tag)
    ref = api("/git/ref/tags/"+tag,missing=True)
    if ref and (ref["object"]["type"]!="tag" or ref["object"]["sha"]!=oid):
        raise ValueError("legacy tag changed: "+tag)
    old = api("/releases/tags/"+tag,missing=True)
    if old:
        if old["tag_name"] != tag or [a["name"] for a in old["assets"]] != [tag+".zip"]:
            raise ValueError("unexpected legacy assets: "+tag)
        api("/releases/"+str(old["id"]), "DELETE")
    if ref:
        api("/git/refs/tags/"+tag,"DELETE")
    if api("/git/ref/tags/"+tag,missing=True) or api("/releases/tags/"+tag,missing=True):
        raise ValueError("withdrawal not verified: "+tag)
    removed.append(tag)
receipt = {"source":commit,"releases":receipts,"withdrawn":removed,"run":os.environ["GITHUB_RUN_ID"]}
out = Path("release-receipts")/(commit+".json")
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(receipt,indent=2)+"\n")
print(json.dumps(receipt,indent=2))
