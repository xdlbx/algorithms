package main

import (
	"math/bits"
	"slices"

	"github.com/jfcg/sorty/v2"
	"github.com/klauspost/radsort"
	"github.com/shawnsmithdev/zermelo/v2"
)

func extrema(keys []uint64) (uint64, uint64) {
	lo, hi := keys[0], keys[0]
	for _, x := range keys[1:] {
		lo = min(lo, x)
		hi = max(hi, x)
	}
	return lo, hi
}

func presenceBitmap(keys []uint64) string {
	if len(keys) < 2 {
		return "trivial"
	}
	lo, hi := extrema(keys)
	lastWord := (hi - lo) >> 6
	if lastWord >= uint64(len(keys)) {
		slices.Sort(keys)
		return "range_fallback"
	}
	set := make([]uint64, int(lastWord)+1)
	for _, x := range keys {
		d := x - lo
		mask := uint64(1) << (d & 63)
		if set[d>>6]&mask != 0 {
			slices.Sort(keys)
			return "duplicate_fallback"
		}
		set[d>>6] |= mask
	}
	i := 0
	for b, word := range set {
		for word != 0 {
			keys[i] = lo + (uint64(b) << 6) + uint64(bits.TrailingZeros64(word))
			i++
			word &= word - 1
		}
	}
	return "bitmap"
}

func counting16(keys []uint64) string {
	if len(keys) < 2 {
		return "trivial"
	}
	lo, hi := extrema(keys)
	span := hi - lo
	if span/16 >= uint64(len(keys)) || span >= uint64(^uint(0)>>1) {
		slices.Sort(keys)
		return "range_fallback"
	}
	histogram := make([]int, int(span)+1)
	for _, x := range keys {
		histogram[x-lo]++
	}
	out := 0
	for b, count := range histogram {
		for j := 0; j < count; j++ {
			keys[out] = lo + uint64(b)
			out++
		}
	}
	return "counted"
}

func verifiedProgression(keys []uint64) string {
	n := len(keys)
	if n < 2 {
		return "trivial"
	}
	lo, hi := extrema(keys)
	span := hi - lo
	if span == 0 {
		return "constant"
	}
	gapCount := uint64(n - 1)
	if span%gapCount != 0 {
		slices.Sort(keys)
		return "range_fallback"
	}
	step := span / gapCount
	seen := make([]bool, n)
	for _, x := range keys {
		d := x - lo
		if d%step != 0 || seen[d/step] {
			slices.Sort(keys)
			return "collision_fallback"
		}
		seen[d/step] = true
	}
	for i := range keys {
		keys[i] = lo + uint64(i)*step
	}
	return "progression"
}

func init() {
	methods = append(methods,
		method{"sorty-native-default", func(a []uint64) string { sorty.SortSlice(a); return "library" }},
		method{"zermelo-native", func(a []uint64) string { zermelo.Sort(a); return "library" }},
		method{"radsort-native", func(a []uint64) string { radsort.Uint64s(a); return "library" }},
		method{"verified-progression", verifiedProgression}, method{"counting-16", counting16},
		method{"bounded-presence-bitmap", presenceBitmap},
	)
}
