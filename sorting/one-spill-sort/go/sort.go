// Package onespill sorts unsigned 64-bit keys in place.
package onespill

import (
	"math/bits"
	"slices"
)

// Sort rearranges keys into ascending order and returns the route used.
// Nil and empty slices are valid inputs. The caller retains the backing array.
func Sort(keys []uint64) string {
	n := len(keys)
	if n < 2 {
		return "trivial"
	}
	lo, hi := keys[0], keys[0]
	for _, x := range keys[1:] {
		lo = min(lo, x)
		hi = max(hi, x)
	}
	quotient := (hi - lo) / uint64(n)
	shift := bits.Len64(quotient)
	first := lo >> shift
	if (hi>>shift)-first != uint64(n-1) {
		slices.Sort(keys)
		return "range_fallback"
	}
	used := make([]bool, n)
	slots := make([]uint64, n)
	double := -1
	var extra uint64
	for _, x := range keys {
		bin := int((x >> shift) - first)
		if used[bin] {
			if double >= 0 {
				slices.Sort(keys)
				return "collision_fallback"
			}
			double, extra = bin, x
		} else {
			used[bin] = true
			slots[bin] = x
		}
	}
	if double < 0 {
		copy(keys, slots)
		return "placed"
	}
	// Exactly one vacant bin and one double bin, with all source keys still intact.
	out := 0
	for i, x := range slots {
		if !used[i] {
			continue
		}
		if i == double {
			keys[out] = min(x, extra)
			out++
			x = max(x, extra)
		}
		keys[out] = x
		out++
	}
	return "repaired"
}
