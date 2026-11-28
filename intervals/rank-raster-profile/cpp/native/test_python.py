import sys
from array import array
from rank_raster_profile import NativeProfile
native = NativeProfile(sys.argv[-1])
for values in ([0, 0, 1, 3], array("Q", [0, 0, 1, 3])):
    assert native.profile(values, 3) == [(2, 1), (3, 2)]
assert native.profile([2**64-2, 2**64-1], 2**64-1) == [(1, 1), (2, 2**64-2)]
