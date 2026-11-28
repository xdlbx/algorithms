// Package anyspacing sorts unsigned 64-bit keys in place.
package anyspacing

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
	shift := bits.Len64(quotient+1) - 1
	first := lo >> shift
	address := func(x uint64) uint64 { return (x >> shift) - first }
	last := address(hi)
	// A physical Go slice length must fit int even when the fitted mathematical index does not.
	if last >= uint64(^uint(0)>>1) {
		slices.Sort(keys)
		return "range_fallback"
	}
	bins := int(last) + 1
	low := make([]uint64, bins)
	high := make([]uint64, bins)
	load := make([]uint8, bins)
	paired := false
	for _, x := range keys {
		bin := address(x)
		switch load[bin] {
		case 0:
			low[bin] = x
			load[bin] = 1
		case 1:
			high[bin] = x
			load[bin] = 2
			paired = true
		default:
			slices.Sort(keys)
			return "collision_fallback"
		}
	}
	out := 0
	for i, k := range load {
		if k == 0 {
			continue
		}
		a := low[i]
		if k == 2 {
			b := high[i]
			keys[out] = min(a, b)
			out++
			a = max(a, b)
		}
		keys[out] = a
		out++
	}
	if paired {
		return "pairs"
	}
	return "placed"
}
