"""The public Python loader's real ABI behavior and its documented error paths."""

from array import array
import os
from pathlib import Path
from shutil import which
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mean_width_pair_sort_native as native


class TestLoaderProtocol(unittest.TestCase):
    def load_mock(self, library):
        with patch.object(native.ctypes, "CDLL", return_value=library):
            return native.NativeMeanWidthPairSort.load(__file__)

    def test_missing_version_symbol(self):
        with self.assertRaisesRegex(RuntimeError, "version symbol"):
            self.load_mock(SimpleNamespace())

    def test_wrong_version(self):
        with self.assertRaisesRegex(RuntimeError, "found 2"):
            self.load_mock(SimpleNamespace(mwps_abi_version=Mock(return_value=2)))

    def test_missing_sort_symbol(self):
        with self.assertRaisesRegex(RuntimeError, "sort symbol"):
            self.load_mock(SimpleNamespace(mwps_abi_version=Mock(return_value=1)))

    def test_incompatible_element_width_stops_before_ffi(self):
        function = Mock()
        sorter = self.load_mock(
            SimpleNamespace(
                mwps_abi_version=Mock(return_value=1), mwps_sort_u64_v1=function
            )
        )
        data = [9, 0, 1]
        # Real byte-sized storage stands in for a host without an eight-byte 'Q'.
        with patch.object(
            native, "array", side_effect=lambda code, values: array("B", values)
        ):
            with self.assertRaisesRegex(RuntimeError, "64 bits"):
                sorter.sort_in_place(data)
        function.assert_not_called()
        self.assertEqual(data, [9, 0, 1])

    def test_error_codes_keep_original_data(self):
        function = Mock()
        sorter = self.load_mock(
            SimpleNamespace(
                mwps_abi_version=Mock(return_value=1), mwps_sort_u64_v1=function
            )
        )
        for code, expected in (
            (-2, MemoryError),
            (-1, ValueError),
            (-3, RuntimeError),
            (4, RuntimeError),
        ):
            with self.subTest(code=code):
                function.return_value = code
                data = [9, 0, 1]
                with self.assertRaises(expected):
                    sorter.sort_in_place(data)
                self.assertEqual(data, [9, 0, 1])


class TestNativeIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.environ.get("PUBLIC_MWPS"):
            cls.sorter = native.NativeMeanWidthPairSort.load(os.environ["PUBLIC_MWPS"])
            return
        cxx = which(os.environ.get("CXX", "c++"))
        if cxx is None:
            raise unittest.SkipTest(
                "set PUBLIC_MWPS to an ABI 1 library or install a C++20 compiler"
            )
        build = tempfile.TemporaryDirectory()
        cls.addClassCleanup(build.cleanup)
        extension = ".dylib" if sys.platform == "darwin" else ".so"
        lib = Path(build.name) / ("public" + extension)
        subprocess.run(
            [
                cxx,
                "-std=c++20",
                "-O2",
                "-shared",
                "-fPIC",
                HERE.parent / "cpp/native/mean_width_pair_sort.cpp",
                "-o",
                lib,
            ],
            check=True,
        )
        cls.sorter = native.NativeMeanWidthPairSort.load(lib)

    def test_all_routes_with_duplicate_and_unsigned_extrema(self):
        for values, route in (
            ([], "trivial"),
            ([2**64 - 1], "trivial"),
            ([0, 2**64 - 1], "placed"),
            ([15, 0, 1, 9], "pairs"),
            ([1, 0, 0, 29], "collision_fallback"),
        ):
            with self.subTest(route=route, values=values):
                keys = list(values)
                alias = keys
                self.assertEqual(self.sorter.sort_in_place(keys), route)
                self.assertIs(alias, keys)
                self.assertEqual(alias, sorted(values))

    def test_invalid_arguments(self):
        for item, expected in (
            (-1, OverflowError),
            (2**64, OverflowError),
            (None, TypeError),
            (1.5, TypeError),
        ):
            with self.subTest(value=item):
                keys = [9, item, 0]
                with self.assertRaises(expected):
                    self.sorter.sort_in_place(keys)
                self.assertEqual(keys, [9, item, 0])
        with self.assertRaises(TypeError):
            self.sorter.sort_in_place((1, 0))


if __name__ == "__main__":
    unittest.main()
