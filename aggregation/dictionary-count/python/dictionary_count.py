"""Count accepted integer values in valid CPU Arrow arrays.

Compile kernels.c as described in README.md before using the native routines.
Direct source and compiled routines both return a Python integer.
"""

import ctypes as ct
import os
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc

_MODES = {"scalar": 0, "vector": 1, "positive": 2, "adaptive": 3}
_LIBRARY = None


def _library():
    global _LIBRARY
    if _LIBRARY is None:
        suffix = ".dll" if os.name == "nt" else ".so"
        lib = ct.CDLL(str(Path(__file__).with_name("kernels" + suffix)))
        ptr, size = ct.c_void_p, ct.c_size_t
        lib.count_dictionary.argtypes = [ptr, ptr, size, size, ptr, size, ct.c_uint]
        lib.count_raw.argtypes = [ptr, ptr, size, size, ptr, size]
        lib.count_dictionary.restype = lib.count_raw.restype = ct.c_uint64
        _LIBRARY = lib
    return _LIBRARY


def _addresses(array):
    validity, data = array.buffers()
    return (data.address if data else None,
            validity.address if validity is not None and array.null_count else None)


def _check_values(values):
    if any(type(v) is not int or v < -(1 << 63) or v >= 1 << 63 for v in values):
        raise ValueError("accepted values must be signed 64-bit Python integers")


def count_accepted(column, accepted, *, mode="adaptive"):
    """Count matches in an Arrow dictionary<int32, int64> or raw int64 array."""
    if not isinstance(column, pa.Array) or not column.is_cpu:
        raise TypeError("expected one CPU Arrow array")
    if column.type == pa.int64():
        column = pc.dictionary_encode(column)
    if (not pa.types.is_dictionary(column.type) or
            column.type.index_type != pa.int32() or column.type.value_type != pa.int64()):
        raise TypeError("expected dictionary<int32, int64> or int64")
    _check_values(accepted)
    wanted = set(accepted)
    dictionary = column.dictionary.to_pylist()
    # Arrow permits null and repeated dictionary entries. Mark physical slots.
    lut = bytes(v is not None and v in wanted for v in dictionary)
    padded = lut.ljust(16, b"\0")
    indices = column.indices
    data, valid = _addresses(indices)
    return _library().count_dictionary(data, valid, indices.offset, len(indices),
                                       padded, len(lut), _MODES[mode])


def count_raw_direct(column, accepted):
    if not isinstance(column, pa.Array) or not column.is_cpu or column.type != pa.int64():
        raise TypeError("expected one CPU int64 array")
    _check_values(accepted)
    wanted = (ct.c_int64 * len(accepted))(*accepted)
    data, valid = _addresses(column)
    return _library().count_raw(data, valid, column.offset, len(column), wanted, len(wanted))


def count_python(column, accepted):
    _check_values(accepted)
    wanted = set(accepted)
    return sum(v is not None and v in wanted for v in column.to_pylist())


def count_arrow(column, accepted):
    _check_values(accepted)
    mask = pc.is_in(column, value_set=pa.array(accepted, type=pa.int64()), skip_nulls=True)
    return pc.sum(mask).as_py() or 0


def count_arrow_codes(column, accepted):
    _check_values(accepted)
    wanted = set(accepted)
    ids = [i for i, value in enumerate(column.dictionary.to_pylist())
           if value is not None and value in wanted]
    mask = pc.is_in(column.indices, value_set=pa.array(ids, type=pa.int32()), skip_nulls=True)
    return pc.sum(mask).as_py() or 0
