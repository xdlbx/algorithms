"""Width validation, optional dependencies and allocation limits in the study panel."""
import sys
import unittest
from unittest.mock import patch

from test_controls import MAX, controls, oracle


NEW = ("rolling-frequency", "fused-frequency-cdf", "bisect-phase",
       "bounded-frequency-pairs", "bounded-cursor-pairs")
PURE = {"pure-rank", "pure-histogram", "peak-pair", "folded-scan", "residue-sweep", *NEW}


class ControlEdges(unittest.TestCase):
    def test_invalid_width_is_rejected_before_any_data_shortcut(self):
        methods = controls.panel(None, False)
        for name in NEW:
            for xs in ([], [7], [7, 7], [0, 1, 2]):
                for width in (0, -1, MAX + 1, 1.5, "1", None):
                    with self.subTest(name=name, xs=xs, width=width):
                        with self.assertRaisesRegex(ValueError, "positive uint64"):
                            methods[name](xs, width)

    def test_list_only_panel_with_or_without_numpy_request(self):
        # A missing optional dependency must leave all ordinary-list methods usable.
        with patch.dict(sys.modules, {"numpy": None}):
            for ask_numpy in (False, True):
                methods = controls.panel(library=None, include_numpy=ask_numpy)
                self.assertEqual(set(methods), PURE)
                xs = [0, 2, 2, 3, 5, 8]
                expected = oracle(xs, 3)
                for name, method in methods.items():
                    with self.subTest(name=name, ask_numpy=ask_numpy):
                        self.assertEqual(method(xs, 3), expected)

    def test_sparse_and_short_span_have_separate_exact_routes(self):
        methods = controls.panel(None, False)
        # A full-domain spread must not allocate a frequency array. Conversely,
        # an enormous width enclosing the keys has a closed-form split histogram.
        sparse = [0, 1, (1 << 63) + 3, MAX, MAX]
        compact = [MAX - 9, MAX - 9, MAX - 3, MAX]
        sparse_expected = oracle(sparse, 17)
        compact_expected = oracle(compact, MAX)
        old = controls._FROZEN.rank_public._sparse
        for name in NEW:
            with self.subTest(name=name):
                with patch.object(controls._FROZEN.rank_public, "_sparse", wraps=old) as fallback:
                    self.assertEqual(methods[name](sparse, 17), sparse_expected)
                    fallback.assert_called_once_with(sparse, 17)
                    fallback.reset_mock()
                    self.assertEqual(methods[name](compact, MAX), compact_expected)
                    fallback.assert_not_called()


if __name__ == "__main__":
    unittest.main()
