"""Check public package metadata and the historical manifest exception against the checkout."""
import hashlib
import json
import shutil
import subprocess
import tomllib
import unittest
from xml.etree import ElementTree

from verify_release import NS, ROOT


class PackageLicenses(unittest.TestCase):
    def test_package_expressions(self):
        for path in ROOT.glob("*/*/python/pyproject.toml"):
            with self.subTest(path=path):
                project = tomllib.loads(path.read_text())
                self.assertEqual(project["project"]["license"], "CC0-1.0")
        for path in ROOT.glob("*/*/rust/Cargo.toml"):
            with self.subTest(path=path):
                package = tomllib.loads(path.read_text())["package"]
                if (path.relative_to(ROOT).as_posix() == "intervals/rank-raster-profile/rust/Cargo.toml"
                        and package["version"] == "0.1.0"):
                    # This exact live manifest belongs to the paper's packaged reattestation.
                    self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                                     "666dc89239b6051bcc7d7f23a9d2ceb2a912e0bc5932ae31433c877b489b7a21")
                    self.assertEqual(path.with_name("LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())
                else:
                    self.assertEqual(package["license"], "CC0-1.0")
        for path in ROOT.glob("*/*/java/pom.xml"):
            with self.subTest(path=path):
                license = ElementTree.parse(path).find(f"{NS}licenses/{NS}license")
                self.assertEqual(license.findtext(f"{NS}name"), "CC0-1.0")
                self.assertEqual(license.findtext(f"{NS}url"), "https://creativecommons.org/publicdomain/zero/1.0/")
        for path in ROOT.glob("*/*/javascript/package.json"):
            self.assertEqual(json.loads(path.read_text())["license"], "CC0-1.0")
        for path in ROOT.glob("*/*/csharp/src/*.csproj"):
            project = ElementTree.parse(path)
            self.assertEqual(project.findtext("PropertyGroup/PackageLicenseExpression"), "CC0-1.0")
        for path in ROOT.glob("*/*/swift/Package.swift"):
            self.assertEqual(path.with_name("LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())

    @unittest.skipUnless(shutil.which("ruby"), "RubyGems is required to evaluate the gemspecs")
    def test_evaluated_rubygems_licenses(self):
        ruby = """require "rubygems"
ARGV.each do |file|
  gem = Gem::Specification.load(file)
  abort(file) unless gem && gem.licenses == ["CC0-1.0"]
end"""
        specs = sorted(ROOT.glob("*/*/ruby/*.gemspec"))
        self.assertTrue(specs)
        subprocess.run(["ruby", "-e", ruby, *map(str, specs)], check=True)


if __name__ == "__main__":
    unittest.main()
