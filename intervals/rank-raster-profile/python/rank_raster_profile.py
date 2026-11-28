"""Exact shifted peak-load profiles for presorted unsigned integer timestamps."""
from array import array
from collections import Counter
import ctypes

_MAX = (1 << 64) - 1


def _sparse(xs, w):
    bins = Counter()
    moves = []
    for x in xs:
        b, r = divmod(x, w)
        bins[b] += 1
        if r + 1 < w:
            moves.append((r + 1, b))
    moves.sort()
    counts = Counter(bins.values())
    top = max(counts)
    area = Counter()
    last = 0
    for p, b in moves:
        if p != last:
            while counts[top] == 0:
                top -= 1
            area[top] += p - last
            last = p
        a, z = bins[b], bins[b - 1]
        bins[b], bins[b - 1] = a - 1, z + 1
        counts[a] -= 1
        counts[a - 1] += 1
        counts[z] -= 1
        counts[z + 1] += 1
        top = max(top, z + 1)
    while counts[top] == 0:
        top -= 1
    area[top] += w - last
    return sorted(area.items())


def profile(ticks, width):
    """Return (peak, number of phases) pairs. Duplicate sorted ticks count separately."""
    if not isinstance(width, int) or not 1 <= width <= _MAX:
        raise ValueError("width must be a positive uint64")
    n = len(ticks)
    if n < 2 or ticks[0] == ticks[-1]:
        return [(n, width)]
    base = ticks[0]
    span = ticks[-1] - base
    if width > 65536 or span >= 4 << 20 or span > 16*n:
        return _sparse(ticks, width)
    rows = (span + width) // width + 1
    ranks = [0] * ((rows + 1) * width)
    for rank, x in enumerate(ticks, 1):
        ranks[width + x - base + 1] = rank
    carry = 0
    for t in range(width + 1, width + span + 2):
        if ranks[t]:
            carry = ranks[t]
        else:
            ranks[t] = carry
    tail = width + span + 1
    ranks[tail:] = [n] * (len(ranks) - tail)
    peaks = [0] * width
    for row in range(rows):
        start = row * width
        for p in range(width):
            load = ranks[start + width + p] - ranks[start + p]
            if load > peaks[p]:
                peaks[p] = load
    return sorted(Counter(peaks).items())


class NativeProfile:
    """Packed native-endian array('Q') input is borrowed for the duration of a call."""
    def __init__(self, library):
        word = ctypes.c_uint64
        self._lib = ctypes.CDLL(str(library))
        self._fn = self._lib.rr_profile
        self._args = [ctypes.c_void_p, ctypes.c_size_t, word, ctypes.POINTER(word),
                      ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
        self._fn.argtypes = self._args
        self._fn.restype = ctypes.c_int

    def profile(self, ticks, width):
        """Accept a sorted list or an existing native-endian array('Q')."""
        return self._call(self._fn, (), ticks, width)

    def _call(self, fn, prefix, ticks, width):
        if not isinstance(width, int) or not 1 <= width <= _MAX:
            raise ValueError("width must be a positive uint64")
        values = ticks if isinstance(ticks, array) and ticks.typecode == "Q" else array("Q", ticks)
        if values.itemsize != 8:
            raise RuntimeError("native unsigned long long must be eight bytes")
        if len(values) < 2 or values[0] == values[-1]:
            return [(len(values), width)]
        if width > 65536 or values[-1] - values[0] > min((4 << 20) - 1, 16 * len(values)):
            return _sparse(values, width)
        capacity = min(len(values) + 1, width)
        output = (ctypes.c_uint64 * (2 * capacity))()
        used = ctypes.c_size_t()
        # Pin the exporting array even while ctypes releases the GIL. Callers
        # must leave the tick values untouched while a query is in progress.
        with memoryview(values) as pin:
            anchor = ctypes.c_char.from_buffer(pin)
            status = fn(*prefix, ctypes.addressof(anchor), len(values), width, output, capacity, ctypes.byref(used))
            del anchor
        if status == 1:
            return _sparse(values, width)
        if status == 3:
            raise MemoryError("rank raster workspace allocation failed")
        if status:
            raise ValueError("invalid native profile arguments")
        return [(output[2*i], output[2*i+1]) for i in range(used.value)]
