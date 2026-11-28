"""Explicit ctypes binding for the separately built version-1 Mean-Width library."""
from array import array
import ctypes
from pathlib import Path

_ROUTES = ("trivial", "placed", "pairs", "collision_fallback")


class NativeMeanWidthPairSort:
    """Load an explicit shared library path and sort ordinary uint64 lists in place."""

    def __init__(self, path):
        self._library = ctypes.CDLL(str(Path(path).resolve(strict=True)))
        try:
            version = self._library.mwps_abi_version
        except AttributeError as e:
            raise RuntimeError("library lacks the Mean-Width ABI version symbol") from e
        version.argtypes = ()
        version.restype = ctypes.c_uint32
        actual = version()
        if actual != 1:
            raise RuntimeError(f"expected Mean-Width ABI 1, found {actual}")
        try:
            self._sort = self._library.mwps_sort_u64_v1
        except AttributeError as e:
            raise RuntimeError("library lacks the Mean-Width ABI 1 sort symbol") from e
        self._sort.argtypes = (ctypes.c_void_p, ctypes.c_size_t)
        self._sort.restype = ctypes.c_int

    @classmethod
    def load(cls, path):
        return cls(path)

    def sort_in_place(self, keys):
        """Return the selected route. Conversion and native errors occur before writeback."""
        if type(keys) is not list:
            raise TypeError("expected an ordinary list of unsigned 64-bit integers")
        storage = array("Q", keys)
        if storage.itemsize != 8:
            raise RuntimeError("host unsigned long long does not have 64 bits")
        address, count = storage.buffer_info()
        route = self._sort(address, count)
        if route == -2:
            raise MemoryError("native Mean-Width allocation failed")
        if route == -1:
            raise ValueError("native Mean-Width buffer rejected")
        if not 0 <= route < len(_ROUTES):
            raise RuntimeError(f"native Mean-Width sort returned {route}")
        keys[:] = storage.tolist()
        return _ROUTES[route]
