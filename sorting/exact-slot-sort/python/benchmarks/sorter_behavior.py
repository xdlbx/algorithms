"""Common unittest behaviors for each independently packaged sorting port."""

import importlib.util

from check import check_one
from support import FOLDERS, SORTING_ROOT


class SorterBehavior:
    """Mix into unittest.TestCase and declare the candidate's archived slug."""

    def test_complete_outputs_and_routes(self):
        check_one(self.slug)

    def test_source_compatibility_and_aliasing(self):
        folder = SORTING_ROOT / FOLDERS[self.slug] / "python"
        spec = importlib.util.spec_from_file_location(
            "source_sorter", folder / "sorter.py"
        )
        legacy = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(legacy)
        inputs = [2**64 - 1, 2**63, 1, 2**63, 0]
        view = inputs
        legacy.sort_in_place(inputs)
        self.assertIs(view, inputs)
        self.assertEqual(view, [0, 1, 2**63, 2**63, 2**64 - 1])
