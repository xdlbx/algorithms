"""Local integration tests. All ref writes target a disposable bare repository."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
from release_names import identity


def cmd(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL).strip()


class Operations(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cwd = Path.cwd()
        self.addCleanup(os.chdir, self.cwd)
        os.chdir(self.temp.name)
        self.repo = Path("work").absolute()
        self.bare = Path("bare.git").absolute()
        self.repo.mkdir()
        os.chdir(self.repo)
        cmd("git", "init", "-b", "main")
        cmd("git", "config", "user.name", "fixture")
        cmd("git", "config", "user.email", "fixture@example.invalid")
        self.leaf = Path("sorting/demo/python/paper/eligibility.json")
        self.leaf.parent.mkdir(parents=True)
        self.queue = Path("release-queue")
        self.queue.mkdir()
        self.receipts = Path("release-receipts")
        self.receipts.mkdir()
        for f in ("publish.py", "reconcile.py", "release_names.py"):
            shutil.copyfile(HERE / f, self.queue / f)
        self.go = "sorting/demo/go/v0.1.0"
        self.java = "demo-java-v0.1.0"
        self.checker = Path("sorting/exact-slot-sort/python/release/public_evidence.py")
        self.checker.parent.mkdir(parents=True)
        self.checker.write_text("import json\nfrom pathlib import Path\n"
                                "r=json.loads(Path('sorting/demo/python/paper/eligibility.json').read_text())\n"
                                "print(json.dumps(['sorting/demo/'+lang for lang in r['qualified']]))\n")
        cmd("git", "add", str(self.checker))
        self.set_eligible(["java", "go"])
        self.previous = cmd("git", "rev-parse", "HEAD")
        self.oids = {}
        self.published = {}
        self.releases = {}
        self.asset = b"fixture-archive"
        self.sha = hashlib.sha256(self.asset).hexdigest()
        for i, tag in enumerate((self.go, self.java), 1):
            cmd("git", "tag", "-a", tag, "-m", tag)
            oid = cmd("git", "rev-parse", tag)
            self.oids[tag] = oid
            name = "demo-go-v0.1.0.zip" if tag == self.go else tag + ".zip"
            self.published[tag] = {"id": i, "url": "https://example.invalid/release", "asset": name, "sha256": self.sha}
            self.releases[tag] = {"id": i, "tag_name": tag, "body": "", "draft": False, "prerelease": False,
                                  "html_url": self.published[tag]["url"],
                                  "assets":[{"name": name,"digest": "sha256:"+self.sha,"size": len(self.asset)}]}
        cmd("git", "clone", "--bare", str(self.repo), str(self.bare))
        cmd("git", "remote", "add", "origin", str(self.bare))
        cmd("git", "fetch", "origin")
        self.writes = []
        self.env = patch.dict(os.environ, {"GITHUB_REPOSITORY": "xdlbx/algorithms", "GH_TOKEN": "test-fixture", "GITHUB_RUN_ID":"5"})
        self.env.start()
        self.addCleanup(self.env.stop)

    def set_eligible(self, languages, version="0.1.0"):
        self.leaf.write_text(json.dumps({"algorithm":"demo","qualified":languages,
            "entries": {l:{"reason":"paired fixture"} for l in languages}, "versions":{l:version for l in languages}}))
        cmd("git", "add", str(self.leaf))
        cmd("git", "commit", "-m", "qualification record")

    def plan_withdrawal(self, keep_go=True):
        self.set_eligible(["go"] if keep_go else [])
        self.commit = cmd("git","rev-parse","HEAD")
        cmd("git", "push","origin", "main")
        previous = {"source":self.previous, "releases":self.published,"withdrawn":["old"],"run":"1"}
        (self.receipts / (self.previous + ".json")).write_text(json.dumps(previous))
        (self.queue / "manifest.json").write_text(json.dumps({"commit":self.commit,"previous":self.previous,
            "retain":({self.go:self.oids[self.go]} if keep_go else {}),"withdraw":({self.java:self.oids[self.java]} if keep_go else self.oids),"reconcile":True}))

    def api(self, path, method="GET", payload=None, *, optional=False):
        if not path:
            return {"private": True}
        if path.startswith("/releases?"):
            return list(self.releases.values())
        if path.startswith("/git/ref/tags/"):
            tag = unquote(path.removeprefix("/git/ref/tags/"))
            result = subprocess.run(["git","--git-dir",str(self.bare),"show-ref","--verify","--hash","refs/tags/"+tag],capture_output=True,text=True)
            if result.returncode == 0: return {"object":{"type":"tag","sha":result.stdout.strip()}}
        elif path.startswith("/releases/tags/"):
            tag = unquote(path.removeprefix("/releases/tags/"))
            if tag in self.releases: return self.releases[tag]
        elif path.startswith("/releases/"):
            tag = next(t for t,r in self.releases.items() if r["id"]==int(path.rsplit("/",1)[1]))
            self.writes.append((method, tag))
            if method=="PATCH":
                self.releases[tag].update(payload)
                return self.releases[tag]
            if method=="DELETE":
                del self.releases[tag]
                return None
        if optional: return None
        raise HTTPError(path, 404, "fixture missing", {}, None)

    def reconcile(self):
        import reconcile
        with patch.object(reconcile,"api",self.api),contextlib.redirect_stdout(io.StringIO()):
            reconcile.main()

    def test_preflight_and_resumption(self):
        self.plan_withdrawal()
        self.reconcile()
        self.assertEqual(list(self.releases),[self.go])
        self.assertIsNone(self.api("/git/ref/tags/"+self.java, optional=True))
        self.assertEqual(self.api("/git/ref/tags/"+self.go)["object"]["sha"],self.oids[self.go])
        first = json.loads((self.receipts/(self.commit+".json")).read_text())
        self.assertEqual(first["tag_objects"][self.go], {"commit":self.previous,"oid":self.oids[self.go]})
        self.reconcile()
        self.assertEqual(json.loads((self.receipts/(self.commit+".json")).read_text()),first)
        self.assertEqual(self.writes.count(("DELETE", self.java)),1)

    def test_withdraw_entire_catalog_and_replay(self):
        self.plan_withdrawal(keep_go=False)
        self.reconcile()
        self.reconcile()
        self.assertEqual(self.releases, {})
        record = json.loads((self.receipts / (self.commit + ".json")).read_text())
        self.assertEqual(record["releases"], {})
        self.assertEqual(record["tag_objects"], {})
        self.assertEqual(record["registry_tags"], [])
        self.assertEqual(set(record["withdrawn"]), {"old", self.go, self.java})
        self.assertEqual(self.writes.count(("DELETE", self.go)), 1)
        self.assertEqual(self.writes.count(("DELETE", self.java)), 1)

    def test_main_evidence_gate_cannot_be_bypassed_by_positive_manifest(self):
        self.checker.write_text("print('[]')\n")
        cmd("git", "add", str(self.checker))
        self.plan_withdrawal()
        with self.assertRaisesRegex(ValueError, "verified external evidence"):
            self.reconcile()
        self.assertEqual(self.writes, [])

    def test_reconcile_preserves_untracked_release(self):
        self.plan_withdrawal(keep_go=False)
        self.releases["unexpected"]={"id":404,"tag_name":"unexpected"}
        with self.assertRaisesRegex(ValueError, "unaccounted"):
            self.reconcile()
        self.assertEqual(self.writes, [])

    def test_reject_substituted_asset_before_first_write(self):
        self.plan_withdrawal()
        self.releases[self.java]["assets"][0]["digest"] = "sha256:"+"0"*64
        with self.assertRaisesRegex(ValueError, "unexpected release"):
            self.reconcile()
        self.assertEqual(self.writes,[])

    def test_withdraw_publish_and_withdraw_again(self):
        self.plan_withdrawal(keep_go=False)
        self.reconcile()
        first_empty = self.commit
        self.set_eligible(["go"], "0.1.1")
        new_commit = cmd("git", "rev-parse", "HEAD")
        tag = "sorting/demo/go/v0.1.1"
        stem = "demo-go-v0.1.1"
        cmd("git", "tag", "-a", tag, "-m", "requalified, new version")
        oid = cmd("git", "rev-parse", "refs/tags/" + tag)
        cmd("git", "push", "origin", "main", "refs/tags/" + tag)
        for directory in ("assets", "notes"):
            (self.queue / directory).mkdir()
        (self.queue / "assets" / (stem + ".zip")).write_bytes(self.asset)
        (self.queue / "notes" / (stem + ".md")).write_text("new version")
        plan = {"reconcile":True,"commit":new_commit,"previous":first_empty,"retain":{},"withdraw":{},
                "add":{tag:{"oid":oid,"title":"Go fixture","sha256":self.sha}}}
        (self.queue / "manifest.json").write_text(json.dumps(plan))

        created = []
        real_run = subprocess.run
        def publish(argv, **kwargs):
            if list(argv[:3]) != ["gh", "release", "create"]:
                return real_run(argv, **kwargs)
            self.assertEqual(argv[3], tag)
            self.assertEqual(Path(argv[4]).name, stem + ".zip")
            self.assertEqual(Path(argv[-1]).name, stem + ".md")
            created.append(tag)
            self.releases[tag] = {"id":80,"tag_name":tag,"body":"new version","draft":False,"prerelease":False,
                                  "html_url":"https://example.invalid/new",
                                  "assets":[{"name":stem+".zip","digest":"sha256:"+self.sha,"size":len(self.asset)}]}
            return subprocess.CompletedProcess(argv, 0)
        with patch("subprocess.run", publish):
            self.reconcile()
            self.reconcile()
        self.assertEqual(created, [tag])
        middle = json.loads((self.receipts / (new_commit + ".json")).read_text())
        self.assertEqual(middle["withdrawal_objects"][self.java]["oid"], self.oids[self.java])
        self.assertEqual(middle["previous"], first_empty)
        self.assertEqual(middle["registry_tags"], [tag])
        self.assertEqual(middle["tag_objects"][tag], {"oid":oid, "commit":new_commit})
        self.assertEqual(set(middle["withdrawn"]), {"old", self.java, self.go})
        self.assertTrue(set(middle["withdrawn"]).isdisjoint(middle["releases"]))
        self.assertEqual(middle["releases"][tag]["sha256"], self.sha)
        self.set_eligible([])
        third = cmd("git", "rev-parse", "HEAD")
        cmd("git", "push", "origin", "main")
        (self.queue / "manifest.json").write_text(json.dumps({
            "reconcile":True,"previous":new_commit,"commit":third,"retain":{},"withdraw":{tag:oid}}))
        self.reconcile()
        self.reconcile()
        last = json.loads((self.receipts / (third + ".json")).read_text())
        self.assertEqual(last["previous"], new_commit)
        self.assertEqual(last["registry_tags"], [])
        self.assertEqual(last["withdrawal_objects"][tag]["oid"], oid)
        self.assertEqual(last["withdrawal_objects"][tag]["id"], 80)
        self.assertEqual(set(last["withdrawn"]), {"old", self.java, self.go, tag})
        self.assertIsNone(self.api("/git/ref/tags/" + tag, optional=True))
        self.assertEqual(self.writes.count(("DELETE", tag)), 1)
        # A retired package version cannot be reactivated, even at the correct main and with a new queue.
        self.set_eligible(["go"], "0.1.1")
        fourth = cmd("git", "rev-parse", "HEAD")
        cmd("git", "push", "origin", "main")
        plan.update(previous=third, commit=fourth)
        (self.queue / "manifest.json").write_text(json.dumps(plan))
        with self.assertRaisesRegex(ValueError, "audited manifests"):
            self.reconcile()
        self.assertEqual(self.releases, {})
        # A stale prior receipt must not erase cumulative history.
        plan["previous"] = first_empty
        (self.queue / "manifest.json").write_text(json.dumps(plan))
        with self.assertRaisesRegex(ValueError, "latest receipt"):
            self.reconcile()

    def test_launch_marker_is_one_way_even_if_later_deleted(self):
        self.plan_withdrawal(keep_go=False)
        marker = self.queue / "PUBLIC-LAUNCH-CLOSED"
        marker.write_text("private operations ended")
        cmd("git", "add", str(marker))
        cmd("git", "commit", "-m", "close private release operations")
        cmd("git", "rm", str(marker))
        cmd("git", "commit", "-m", "simulate accidental removal")
        with self.assertRaisesRegex(ValueError, "permanently closed"):
            self.reconcile()
        self.assertEqual(self.writes, [])
        self.assertEqual(set(self.releases), {self.java, self.go})

    def test_naming(self):
        self.assertEqual(identity("intervals/demo","demo","java","1.2.3"), ("demo-java-v1.2.3","demo-java-v1.2.3"))
        with self.assertRaises(ValueError):
            identity("sorting/../secrets","demo","go","1.2.3")


if __name__ == "__main__":
    unittest.main()
