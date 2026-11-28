"""Seal an installed package, then run the four registered YJIT worker processes."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1]
import importlib.util
sys.path.insert(0, str(STUDY))
spec = importlib.util.spec_from_file_location("primary_runner", STUDY / "run.py")
primary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(primary)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("seal", "measure"))
    p.add_argument("--ruby", type=Path, required=True)
    p.add_argument("--installation", type=Path, required=True)
    p.add_argument("--fixtures", type=Path)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    env = {k: v for k, v in os.environ.items() if not k.startswith(("RUBY_YJIT", "RUBY_ZJIT")) and k != "RUBYOPT"}
    build = json.loads(subprocess.check_output([args.ruby, "--yjit", HERE / "install_probe.rb"], text=True, env=env))
    native = Path(build.pop("installed_object")).resolve()
    if args.command == "seal":
        with args.installation.open("x") as f:
            f.write(json.dumps(build, sort_keys=True, indent=2) + "\n")
        return
    if json.loads(args.installation.read_text()) != build:
        raise ValueError("Installed build differs from pre-timing seal")
    if not args.fixtures or not args.out:
        p.error("measure requires --fixtures and --out")
    # Keep the original worker byte-identical; its relative panel import selects the
    # installed-entry adapter, inside the original process-startup accounting.
    with tempfile.TemporaryDirectory() as d:
        stage = Path(d)
        shutil.copyfile(STUDY / "worker.rb", stage / "worker.rb")
        (stage / "panel.rb").write_text("require " + json.dumps(str(HERE / "installed_panel.rb")) + "\n")
        primary.HERE = stage
        primary.MODES = {"yjit": primary.MODES["yjit"]}
        primary.run(args.ruby.resolve(), native, native, args.fixtures.resolve(), args.out.resolve())


if __name__ == "__main__":
    main()
