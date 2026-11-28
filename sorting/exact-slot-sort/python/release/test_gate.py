"""Regression checks for independent eligibility, versions and archive membership, using temp fixtures."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from argparse import Namespace
from contextlib import redirect_stdout
from io import StringIO
from public_evidence import PROTOCOLS
from verify_release import local_ports
import unittest

from build_bundles import digest, members_for, package_name, sources, verify_archive, zipped, cpp_package_files, docs
from verify_release import ROOT, Port, eligible, selected, identity, manifest, module_path, release_tag, validate_go_mod


class ReleaseGateTest(unittest.TestCase):
    def setUp(self):
        checker = patch.dict(PROTOCOLS, {"test-release": lambda root, leaf, lang, spec: None})
        checker.start()
        self.addCleanup(checker.stop)
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        (self.root / "LICENSE").write_bytes((ROOT / "LICENSE").read_bytes())
        self.leaf = self.root / "sorting/demo"
        (self.leaf / "python/paper").mkdir(parents=True)
        self.audit = self.leaf / "python/paper/eligibility.json"
        (self.leaf / "Demo.lean").write_text("def answer := 42\n")
        (self.leaf / "Demo.pdf").write_bytes(b"paper fixture")
        cpp = self.leaf / "cpp"
        cpp.mkdir()
        (cpp / "README.md").write_text("# C++\n")
        (cpp / "VERSION.txt").write_text("0.1.1\n")
        (cpp / "sort.hpp").write_text("#pragma once\n")
        self.port = Port(self.leaf, "cpp", "0.1.1", "demo-cpp-v0.1.1", None)

    def allow(self, *langs):
        self.audit.write_text(json.dumps({"qualified": list(langs), "release_evidence":"public-workloads",
                                         "entries":{lang:{"public_evidence":{"protocol":"test-release"}} for lang in langs}}))

    def test_eligibility(self):
        with self.assertRaises(ValueError):
            eligible(self.leaf)
        for langs in [("cpp", "cpp"), ("rust",), ("unknown",)]:
            self.allow(*langs)
            with self.assertRaises(ValueError):
                eligible(self.leaf)
        self.allow("cpp")
        self.assertEqual(selected(self.root), [(self.leaf, "cpp")])
        with self.assertRaises(ValueError):
            selected(self.root, ["demo"], ["python"])
        self.allow()
        self.assertEqual(selected(self.root), [])
        with self.assertRaises(ValueError):
            selected(self.root, ["demo"], ["cpp"])

    def test_empty_catalog_build_verify_and_consume(self):
        self.allow()
        self.assertEqual(selected(self.root, languages=["go"]), [])
        tools = Path(__file__).resolve().parent
        assets = self.root / "assets"
        for name, flags, expected in (
            ("build_bundles.py", ["--output", str(assets)], "0 qualified language releases"),
            ("verify_release.py", ["--assets", str(assets), "--exact-assets"], "0 qualified language releases"),
            ("check_consumers.py", ["--assets", str(assets)], "0 qualified package consumers passed"),
        ):
            result = subprocess.run([sys.executable, str(tools / name), "--root", str(self.root),
                                     "--require-tags", *flags], text=True, capture_output=True, check=True)
            self.assertEqual(result.stdout.strip(), expected)
        (assets / "obsolete.zip").touch()
        rejected = subprocess.run([sys.executable, str(tools / "verify_release.py"), "--root", str(self.root),
                                   "--assets", str(assets), "--exact-assets"], capture_output=True)
        self.assertNotEqual(rejected.returncode, 0)

    def test_discovery_pilot_cannot_produce_a_release(self):
        audit = self.leaf / "python/paper/eligibility.json"
        audit.unlink(missing_ok=True)
        study = self.leaf / "pilot.json"
        data = {"schema": 1, "algorithm": self.leaf.name, "stage": "discovery",
                "qualified": [], "evidence": "result.csv"}
        study.write_text(json.dumps(data))
        (self.leaf / "result.csv").write_text("worker,ratio\nA,1.2\n")
        self.assertEqual(eligible(self.leaf), [])
        for invalid in (dict(data, qualified=["cpp"]), dict(data, evidence="../result.csv"),
                        dict(data, evidence="missing.csv"), [], dict(data, stage="qualified")):
            with self.subTest(invalid=invalid):
                study.write_text(json.dumps(invalid))
                with self.assertRaises(ValueError):
                    eligible(self.leaf)
        study.write_text(json.dumps(data))
        self.allow("cpp")
        with self.assertRaises(ValueError):
            eligible(self.leaf)

    def test_independent_versions(self):
        self.assertEqual(identity(self.leaf, "cpp", "0.1.1"), "0.1.1")
        self.assertEqual(identity(self.leaf, "python", '[project]\nname="demo"\nversion="1.2.3"'), "1.2.3")

    def test_go_module_pin_and_flat_asset_are_separate(self):
        folder = self.leaf / "go"
        folder.mkdir()
        self.allow("go")
        (folder / "version.txt").write_text("0.1.0")
        self.assertEqual(manifest(self.leaf, "go").name, "version.txt")
        self.assertEqual(module_path(self.leaf, "0.1.0"), "github.com/xdlbx/algorithms/sorting/demo/go")
        self.assertEqual(module_path(self.leaf, "2.1.0"), "github.com/xdlbx/algorithms/sorting/demo/go/v2")
        tag = release_tag(self.leaf, "go", "0.1.0")
        self.assertEqual(tag, "sorting/demo/go/v0.1.0")
        self.assertEqual(Port(self.leaf, "go", "0.1.0", tag, None).asset_stem, "demo-go-v0.1.0")
        self.assertEqual(release_tag(self.leaf, "cpp", "0.1.1"), "demo-cpp-v0.1.1")
        self.allow()
        with self.assertRaises(ValueError):
            selected(self.root, ["demo"], ["go"])

    def test_go_module_identity(self):
        if not shutil.which(os.getenv("GO", "go")):
            self.skipTest("Go is required to parse go.mod")
        folder = self.leaf / "go"
        folder.mkdir()
        path = folder / "go.mod"
        path.write_text('module "github.com/xdlbx/algorithms/sorting/demo/go" // valid\n\ngo 1.22\n')
        validate_go_mod(self.leaf, "0.1.0")
        path.write_text("module example.org/wrong\n\ngo 1.22\n")
        with self.assertRaises(ValueError):
            validate_go_mod(self.leaf, "0.1.0")

    def test_new_bundles_include_license_in_both_offline_archives(self):
        self.allow("cpp")
        license_text = (self.root / "LICENSE").read_bytes()
        inputs = sources(self.port)
        self.assertEqual(inputs["LICENSE"], license_text)
        package = zipped(cpp_package_files(inputs))
        outer = members_for(self.port, package, docs(self.port))
        self.assertEqual(outer["LICENSE"], license_text)
        self.assertIn(b"CC0-1.0", outer["README.md"])
        self.assertIn((digest(license_text) + "  LICENSE\n").encode(), outer["SHA256SUMS"])
        archive = self.root / (self.port.tag + ".zip")
        archive.write_bytes(zipped(outer))
        verify_archive(archive, self.port, self.root)
        # Recalculating every checksum cannot remove either the inner or outer dedication.
        stripped = zipped({k: v for k, v in cpp_package_files(inputs).items() if k != "LICENSE"})
        for missing in (members_for(self.port, stripped, docs(self.port)),
                        members_for(self.port, package, {k: v for k, v in docs(self.port).items() if k != "LICENSE"})):
            archive.write_bytes(zipped(missing))
            with self.assertRaises(ValueError):
                verify_archive(archive, self.port, self.root)

    def test_modified_members_rejected_even_with_rewritten_checksums(self):
        self.allow("cpp")
        inputs = sources(self.port)
        package = zipped(cpp_package_files(inputs))
        files = members_for(self.port, package, docs(self.port))
        archive = self.root / (self.port.tag + ".zip")
        archive.write_bytes(zipped(files))
        verify_archive(archive, self.port, self.root)
        for filename, payload in [("unexpected.gem", b"other port"), ("Demo.pdf", b"changed"),
                                  ("packages/" + package_name(self.port), zipped({"sort.hpp": b"altered"}))]:
            tampered = {**files, filename: payload}
            tampered["SHA256SUMS"] = "".join(f"{digest(v)}  {k}\n" for k, v in sorted(tampered.items())
                                              if k != "SHA256SUMS").encode()
            archive.write_bytes(zipped(tampered))
            with self.assertRaises(ValueError):
                verify_archive(archive, self.port, self.root)


class TaggedSnapshotTest(unittest.TestCase):
    def test_current_docs_do_not_change_retained_release(self):
        # Reuse an actual historical annotated tag. This test never creates, moves or pushes tags.
        slug = "one-spill-sort"
        tag = f"{slug}-cpp-v0.1.1"
        if subprocess.run(["git", "-C", ROOT, "show-ref", "--quiet", "--verify", "refs/tags/" + tag]).returncode:
            self.skipTest(f"existing {tag} tag is unavailable")
        with TemporaryDirectory() as d:
            temp = Path(d)
            repo = temp / "later"
            subprocess.run(["git", "clone", "--quiet", "--local", "--no-checkout", ROOT, repo], check=True)
            subprocess.run(["git", "-C", repo, "checkout", "--quiet", "--detach", tag], check=True)
            tools = Path(__file__).resolve().parent
            common = ["--root", repo, "--algorithm", slug, "--language", "cpp"]
            def run(file, flags, success=True):
                process = subprocess.run([sys.executable, tools / file, *common, *flags], capture_output=True, text=True)
                self.assertEqual(process.returncode == 0, success, process.stderr + process.stdout)
            one, two = temp / "clean", temp / "later-build"
            # A retired pre-policy archive can be replayed by its own immutable recipe.
            # The modern selection gate cannot promote the same pre-policy manifest.
            run("build_bundles.py", ["--output", one, "--at-head"], success=False)
            commit = subprocess.check_output(["git", "-C", repo, "rev-parse", tag + "^{commit}"], text=True).strip()
            archive_port = Port(repo / "sorting" / slug, "cpp", "0.1.1", tag, commit)
            def archive(script, flags):
                with redirect_stdout(StringIO()):
                    self.assertEqual(list(local_ports([archive_port], Namespace(root=repo, at_head=False), script, flags)), [])
            archive("build_bundles.py", ["--output", one])
            leaf = repo / "sorting" / slug
            for relative in ("One-Spill-Sort.pdf", "OneSpillSort.lean", "cpp/README.md"):
                file = leaf / relative
                file.write_bytes(file.read_bytes() + b"\nrevised fixture\n")
            run("verify_release.py", ["--at-head"], success=False)
            subprocess.run(["git", "-C", repo, "-c", "user.name=QA fixture", "-c", "user.email=qa@example.invalid",
                            "commit", "-qam", "Docs-only change after a retained package pin"], check=True)
            archive("verify_release.py", ["--assets", one, "--exact-assets"])
            archive("build_bundles.py", ["--output", two, "--rebuild"])
            self.assertEqual((one / (tag + ".zip")).read_bytes(), (two / (tag + ".zip")).read_bytes())
            run("verify_release.py", ["--at-head"], success=False)


if __name__ == "__main__":
    unittest.main()
