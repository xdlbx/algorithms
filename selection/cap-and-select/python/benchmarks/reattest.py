"""Repeat the July screen through an installed Cap and Select wheel."""

import argparse
from pathlib import Path
import sys

# Import the installed module before loading benchmark helpers from the checkout.
import cap_and_select

HERE = Path(__file__).resolve().parent
if not Path(cap_and_select.__file__).resolve().is_relative_to(Path(sys.prefix).resolve()):
    raise RuntimeError("install the wheel in the test environment before timing")
sys.path.insert(0, str(HERE))
from challenge import measure, upstream_methods  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lib", type=Path, required=True)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--arrays", type=Path, required=True)
    parser.add_argument("--worker", choices=("A", "B"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.phase = "july"
    methods = {**cap_and_select.native_methods(args.lib.resolve()), **upstream_methods(args.upstream.resolve())}
    methods["striped"] = cap_and_select.select_native
    measure(args, methods)


if __name__ == "__main__":
    main()
