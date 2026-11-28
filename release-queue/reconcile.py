"""Apply a reviewed private publication cycle and preserve its receipt chain."""

import hashlib
import json
import re
import os
import subprocess
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from release_names import identity, verified_catalog

REPO = os.environ["GITHUB_REPOSITORY"]
QUEUE = Path("release-queue/manifest.json")
RECEIPTS = Path("release-receipts")
HEADING = "### Current qualification"


def api(path, method="GET", payload=None, *, optional=False):
    request = Request(
        f"https://api.github.com/repos/{REPO}{path}",
        method=method,
        headers={
            "Authorization": "Bearer " + os.environ["GH_TOKEN"],
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
        data=json.dumps(payload).encode() if payload is not None else None,
    )
    try:
        with urlopen(request) as response:
            raw = response.read()
    except HTTPError as error:
        if optional and error.code == 404:
            return None
        raise
    return json.loads(raw) if raw else None


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def eligibility(commit):
    entries = {}
    port_names = set()
    paths = git("ls-tree", "-r", "--name-only", commit).splitlines()
    rooted = {"/".join(p.split("/")[:2]) for p in paths if p.count("/") == 2 and p.endswith(".lean")}
    present = {p.partition("/python/")[0] for p in paths if p.endswith("/python/paper/eligibility.json")}
    if not present or not rooted <= present:
        raise ValueError("missing committed eligibility manifests")
    for path in paths:
        if not path.endswith("/python/paper/eligibility.json"):
            continue
        directory, _, _ = path.partition("/python/")
        manifest = json.loads(git("show", f"{commit}:{path}"))
        for lang in manifest["qualified"]:
            version = manifest["versions"][lang]
            tag, stem = identity(directory, manifest["algorithm"], lang, version)
            if tag in entries:
                raise ValueError(f"duplicate tag {tag}")
            entries[tag] = directory, manifest["entries"][lang]["reason"], stem
            port_names.add(directory + "/" + lang)
    if verified_catalog(commit) != port_names:
        raise ValueError("release plan disagrees with the verified external evidence")
    return entries


def check_remote(tag, oid, expected, *, optional):
    ref = api("/git/ref/tags/" + quote(tag, safe="/"), optional=optional)
    release = api("/releases/tags/" + quote(tag, safe=""), optional=optional)
    if ref and (ref["object"]["type"] != "tag" or ref["object"]["sha"] != oid):
        raise ValueError(f"tag identity changed: {tag}")
    if release:
        assets = release["assets"]
        if (
            release["id"] != expected["id"]
            or release["tag_name"] != tag
            or release["draft"]
            or release["prerelease"]
            or len(assets) != 1
            or assets[0]["name"] != expected["asset"]
            or assets[0]["digest"] != "sha256:" + expected["sha256"]
        ):
            raise ValueError(f"unexpected release or asset: {tag}")
    return ref, release


def registry():
    tags = set()
    for page in range(1, 1000):
        batch = api(f"/releases?per_page=100&page={page}")
        for release in batch:
            tag = release["tag_name"]
            if tag in tags:
                raise ValueError(f"duplicate registry release: {tag}")
            tags.add(tag)
        if len(batch) < 100:
            return tags
    raise ValueError("release registry exceeds pagination limit")


def check_prelaunch():
    marker = "release-queue/PUBLIC-LAUNCH-CLOSED"
    if Path(marker).exists() or git("log", "--full-history", "-1", "--format=%H", "HEAD", "origin/main", "--", marker):
        raise ValueError("prelaunch release operations permanently closed")


def check_receipt_head(previous, commit):
    records = [json.loads(path.read_text()) for path in RECEIPTS.glob("*.json")]
    heads = {r["source"] for r in records} - {r.get("previous") for r in records}
    prior_at_target = next((r for r in records if r["source"] == commit), None)
    if (commit == previous or (heads != {previous} and heads != {commit})
            or (prior_at_target and prior_at_target.get("previous") != previous)):
        raise ValueError("queue must extend the latest receipt or retry the same cycle")


def check_new_release(tag, data, stem, *, optional):
    release = api("/releases/tags/" + quote(tag, safe=""), optional=optional)
    if release is None:
        return None
    asset_path = QUEUE.parent / "assets" / (stem + ".zip")
    assets = release["assets"]
    if (release["tag_name"] != tag or release["draft"] or release["prerelease"]
            or len(assets) != 1 or assets[0]["name"] != asset_path.name
            or assets[0]["size"] != asset_path.stat().st_size
            or assets[0]["digest"] != "sha256:" + data["sha256"]):
        raise ValueError("unexpected newly published release: " + tag)
    return {"id": release["id"], "url": release["html_url"], "asset": asset_path.name, "sha256": data["sha256"]}


def main():
    check_prelaunch()
    plan = json.loads(QUEUE.read_text())
    previous = json.loads((RECEIPTS / (plan["previous"] + ".json")).read_text())
    commit = plan["commit"]
    if (
        REPO != "xdlbx/algorithms"
        or not api("")["private"]
        or git("rev-parse", "origin/main") != commit
        or previous["source"] != plan["previous"]
        or not isinstance(plan.get("retain"), dict)
        or not isinstance(plan.get("withdraw"), dict)
    ):
        raise ValueError("incorrect repository or publication revision")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", previous["source"], commit], check=True
    )
    check_receipt_head(previous["source"], commit)
    entries = eligibility(commit)
    published = previous["releases"]
    retained, withdrawn = plan["retain"], plan["withdraw"]
    additions = plan.get("add", {})
    if not isinstance(additions, dict):
        raise ValueError("additions must be a tag mapping")
    retired = set(previous["withdrawn"])
    if (
        set(retained) & set(withdrawn) or set(published) & retired
        or set(additions) & (set(published) | retired)
        or set(entries) != set(retained) | set(additions)
        or set(published) != set(retained) | set(withdrawn)
    ):
        raise ValueError("planned changes disagree with the audited manifests")

    if registry() - set(published) - set(additions):
        raise ValueError("private registry contains an unaccounted release")

    # A retry after withdrawal may clone a fresh repository without those
    # unreachable annotated-tag objects. Verify each remaining live identity.
    tag_objects = previous.get("tag_objects", {})
    verified_objects = {}
    withdrawal_objects = dict(previous.get("withdrawal_objects", {}))
    for tag, oid in {**retained, **withdrawn}.items():
        ref, _ = check_remote(tag, oid, published[tag], optional=tag in withdrawn)
        original_commit = tag_objects.get(tag, {}).get("commit", previous["source"])
        original_oid = tag_objects.get(tag, {}).get("oid", oid)
        if oid != original_oid:
            raise ValueError(f"annotation differs from the previous receipt: {tag}")
        if ref is not None:
            if git("cat-file", "-t", oid) != "tag" or git("rev-parse", oid + "^{commit}") != original_commit:
                raise ValueError(f"tag does not identify the original release source: {tag}")
        if tag in retained:
            verified_objects[tag] = {"oid": oid, "commit": original_commit}
        else:
            withdrawal_objects[tag] = {**published[tag], "oid": oid, "commit": original_commit}
    # Preflight every proposed identity and upload before the first remote write.
    new_records = {}
    for tag, data in additions.items():
        stem = entries[tag][2]
        asset = QUEUE.parent / "assets" / (stem + ".zip")
        notes = QUEUE.parent / "notes" / (stem + ".md")
        ref = api("/git/ref/tags/" + quote(tag, safe="/"))
        oid = data["oid"]
        if (not re.fullmatch("[0-9a-f]{40}", oid) or ref["object"]["type"] != "tag" or ref["object"]["sha"] != oid
                or git("cat-file", "-t", oid) != "tag" or git("rev-parse", oid + "^{commit}") != commit
                or not isinstance(data["title"], str) or not data["title"].strip()
                or not notes.is_file() or not re.fullmatch("[0-9a-f]{64}", data["sha256"])
                or hashlib.sha256(asset.read_bytes()).hexdigest() != data["sha256"]):
            raise ValueError("unverified new pin or package: " + tag)
        new_records[tag] = check_new_release(tag, data, stem, optional=True)
        verified_objects[tag] = {"oid": oid, "commit": commit}

    for tag, record in new_records.items():
        if record is None:
            data = additions[tag]
            stem = entries[tag][2]
            subprocess.run(["gh", "release", "create", tag, str(QUEUE.parent / "assets" / (stem + ".zip")),
                            "--repo", REPO, "--verify-tag", "--latest=false", "--title", data["title"],
                            "--notes-file", str(QUEUE.parent / "notes" / (stem + ".md"))], check=True)
            new_records[tag] = check_new_release(tag, data, stem, optional=False)
    for tag in retained:
        directory, reason, _ = entries[tag]
        url = f"https://github.com/{REPO}/tree/{commit}/{directory}"
        body = (
            f"{HEADING}\n\n{reason}\n\n[Updated paper, benchmarks and source]({url}). "
            "The versioned asset and its checksum identify the original release build.\n\n"
            "### Offline package\n\nDownload the attached ZIP for this language. "
            "It includes installation instructions, the tagged source paper, the Lean proof and checksums.\n\n"
            f"Source pin `{tag}`  \nZIP SHA-256 `{published[tag]['sha256']}`"
        )
        updated = api(f"/releases/{published[tag]['id']}", "PATCH", {"body": body})
        if updated["body"] != body or updated["id"] != published[tag]["id"]:
            raise ValueError(f"release notes did not update: {tag}")
    for tag, oid in withdrawn.items():
        ref, release = check_remote(tag, oid, published[tag], optional=True)
        if release:
            api(f"/releases/{release['id']}", "DELETE")
        if ref:
            full_ref = "refs/tags/" + tag
            subprocess.run(
                ["git", "push", f"--force-with-lease={full_ref}:{oid}", "origin", ":" + full_ref],
                check=True,
            )
        if any(check_remote(tag, oid, published[tag], optional=True)):
            raise ValueError(f"withdrawal incomplete: {tag}")
    for tag, oid in retained.items():
        _, release = check_remote(tag, oid, published[tag], optional=False)
        if HEADING not in release["body"] or commit not in release["body"]:
            raise ValueError(f"published notes do not identify the audit: {tag}")
    registry_tags = registry()
    if registry_tags != set(entries):
        raise ValueError("private release registry disagrees with the verified retained set")
    receipt = {
        "source": commit,
        "previous": previous["source"],
        "tag_objects": verified_objects,
        "registry_tags": sorted(registry_tags),
        "withdrawal_objects": withdrawal_objects,
        "releases": {**{tag: published[tag] for tag in sorted(retained)}, **new_records},
        "withdrawn": sorted(set(previous["withdrawn"]) | set(withdrawn)),
        "run": os.environ["GITHUB_RUN_ID"],
    }
    (RECEIPTS / (commit + ".json")).write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
