"""Regression checks for independent eligibility, versions and archive membership, using temp fixtures."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build_bundles import digest, members_for, package_name, sources, verify_archive, zipped, cpp_package_files, docs
from verify_release import Port, eligible, selected, identity


class ReleaseGateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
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
        self.audit.write_text(json.dumps({"qualified": list(langs)}))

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

    def test_independent_versions(self):
        self.assertEqual(identity(self.leaf, "cpp", "0.1.1"), "0.1.1")
        self.assertEqual(identity(self.leaf, "python", '[project]\nname="demo"\nversion="1.2.3"'), "1.2.3")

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


if __name__ == "__main__":
    unittest.main()
