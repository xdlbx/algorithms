"""Exercise integrity checks without modifying any checked-in input or output."""
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import build


class BundleChecks(unittest.TestCase):
    def test_rebuild_is_byte_identical(self):
        reviewed = build.contents()
        archived = (build.HERE / build.ZIP).read_bytes()
        self.assertEqual(build.encode(reviewed), archived)
        build.verify(build.HERE / build.ZIP, build.HERE / build.CHECKSUM, reviewed)

    def test_missing_extra_changed_and_symlink_members(self):
        original = {"module.py": b"original"}
        for mode in ("missing", "extra", "changed", "symlink"):
            with self.subTest(mode), tempfile.TemporaryDirectory() as scratch:
                root = Path(scratch)
                if mode == "symlink":
                    buf = io.BytesIO()
                    with zipfile.ZipFile(buf, "w") as z:
                        info = zipfile.ZipInfo("module.py")
                        info.external_attr = 0o120777 << 16
                        z.writestr(info, b"target")
                    data = buf.getvalue()
                else:
                    files = {"missing": {}, "extra": {**original, "competitor.c": b"unreviewed"},
                             "changed": {"module.py": b"tampered"}}[mode]
                    data = build.encode(files)
                archive = root / build.ZIP
                archive.write_bytes(data)
                sums = root / build.CHECKSUM
                sums.write_text(f"{hashlib.sha256(data).hexdigest()}  {build.ZIP}\n")
                with self.assertRaises(ValueError):
                    build.verify(archive, sums, original)

    def test_manifest_rejects_unreviewed_bytes_and_paths(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            (root / "code.py").write_text("changed")
            (root / "another").mkdir()
            (root / "another/code.py").write_text("changed")
            (root / "link").symlink_to(root / "another", target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "symlink"):
                build.read_regular(root, "link/code.py")
            with self.assertRaisesRegex(ValueError, "unsafe"):
                build.read_regular(root, "../code.py")
            (root / "files.txt").write_text("0" * 64 + "  code.py\n")
            with patch.object(build, "HERE", root), patch.object(build, "ROOT", root):
                with self.assertRaisesRegex(ValueError, "reviewed manifest"):
                    build.contents()

    def test_outer_checksum_cannot_be_substituted(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            (root / build.ZIP).write_bytes(build.encode({"source": b"hello"}))
            (root / build.CHECKSUM).write_text("0" * 64 + "  " + build.ZIP + "\n")
            with self.assertRaisesRegex(ValueError, "checksum"):
                build.verify(root / build.ZIP, root / build.CHECKSUM, {"source": b"hello"})


if __name__ == "__main__":
    unittest.main()
