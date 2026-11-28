"""Unpack, regenerate, or verify the March and September 2019 Ruby 60-second fixtures."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path


HERE = Path(__file__).resolve().parent
SHARED = HERE.parents[2] / "python/benchmarks/pypy-900/prepare.py"
DAYS = (3, 6, 9, 12, 15, 18, 21, 24)


def fixture_tools():
    # Each study gets its own module instance. The shared CLI handles source hashes,
    # date selection, fixed-size ties, and the three independent reference methods.
    spec = spec_from_file_location("packed_taxi_fixture_tools", SHARED)
    tools = module_from_spec(spec)
    spec.loader.exec_module(tools)
    tools.__doc__ = __doc__
    tools.FIXTURES = HERE / "fixtures"
    tools.DAYS = DAYS
    tools.W = 60
    return tools


if __name__ == "__main__":
    fixture_tools().main()
