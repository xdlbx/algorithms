package main

import (
	"cmp"
	"math/bits"
	"slices"

	anyspacing "github.com/xdlbx/algorithms/sorting/any-spacing-pair-sort/go"
	exactslot "github.com/xdlbx/algorithms/sorting/exact-slot-sort/go"
	meanwidth "github.com/xdlbx/algorithms/sorting/mean-width-pair-sort/go"
	onespill "github.com/xdlbx/algorithms/sorting/one-spill-sort/go"
	twinbucket "github.com/xdlbx/algorithms/sorting/twin-bucket-sort/go"
)

type method struct {
	name string
	sort func([]uint64) string
}

var methods = []method{
	{"exact-slot-sort", exactslot.Sort}, {"one-spill-sort", onespill.Sort}, {"twin-bucket-sort", twinbucket.Sort},
	{"any-spacing-pair-sort", anyspacing.Sort}, {"mean-width-pair-sort", meanwidth.Sort},
	{"slices.Sort", func(x []uint64) string { slices.Sort(x); return "library" }},
	{"prescan-slices.Sort", func(x []uint64) string {
		if !slices.IsSorted(x) {
			slices.Sort(x)
		}
		return "library"
	}},
	{"slices.SortStableFunc", func(x []uint64) string { slices.SortStableFunc(x, cmp.Compare[uint64]); return "library" }},
	{"byte-lsd-radix", radix}, {"compressed-counting", counting}, {"matched-bucket", bucket},
}

func radix(keys []uint64) string {
	if len(keys) < 2 {
		return "trivial"
	}
	var diff uint64
	for _, x := range keys {
		diff |= x ^ keys[0]
	}
	active := 0
	for s := uint(0); s < 64; s += 8 {
		if byte(diff>>s) != 0 {
			active++
		}
	}
	if active == 0 {
		return "all_equal"
	}
	tmp := make([]uint64, len(keys))
	src, dst := keys, tmp
	for shift := uint(0); shift < 64; shift += 8 {
		if byte(diff>>shift) == 0 {
			continue
		}
		var offset [256]int
		for _, x := range src {
			offset[byte(x>>shift)]++
		}
		sum := 0
		for i, n := range offset {
			offset[i] = sum
			sum += n
		}
		for _, x := range src {
			digit := byte(x >> shift)
			dst[offset[digit]] = x
			offset[digit]++
		}
		src, dst = dst, src
	}
	if active%2 == 1 {
		copy(keys, src)
	}
	return "radix"
}
func counting(keys []uint64) string {
	if len(keys) < 2 {
		return "trivial"
	}
	lo, hi := keys[0], keys[0]
	var diff uint64
	for _, x := range keys {
		lo = min(lo, x)
		hi = max(hi, x)
		diff |= x ^ keys[0]
	}
	if diff == 0 {
		return "all_equal"
	}
	shift := bits.TrailingZeros64(diff)
	span := (hi - lo) >> shift
	if span/4 >= uint64(len(keys)) || span >= uint64(^uint(0)>>1) {
		slices.Sort(keys)
		return "fallback"
	}
	histogram := make([]int, int(span)+1)
	for _, x := range keys {
		histogram[(x-lo)>>shift]++
	}
	out := 0
	for i, n := range histogram {
		for j := 0; j < n; j++ {
			keys[out] = lo + (uint64(i) << shift)
			out++
		}
	}
	return "counted"
}
func bucket(keys []uint64) string {
	if len(keys) < 2 {
		return "trivial"
	}
	lo, hi := keys[0], keys[0]
	for _, x := range keys {
		lo = min(lo, x)
		hi = max(hi, x)
	}
	shift := bits.Len64((hi - lo) / uint64(len(keys)))
	first := lo >> shift
	last := (hi >> shift) - first
	if last >= uint64(^uint(0)>>1)-1 {
		slices.Sort(keys)
		return "fallback"
	}
	bins := int(last) + 1
	offset := make([]int, bins+1)
	for _, x := range keys {
		offset[int((x>>shift)-first)+1]++
	}
	for i := 1; i <= bins; i++ {
		offset[i] += offset[i-1]
	}
	write := slices.Clone(offset[:bins])
	tmp := make([]uint64, len(keys))
	for _, x := range keys {
		bin := (x >> shift) - first
		tmp[write[bin]] = x
		write[bin]++
	}
	for b := 0; b < bins; b++ {
		if offset[b+1]-offset[b] > 1 {
			slices.Sort(tmp[offset[b]:offset[b+1]])
		}
	}
	copy(keys, tmp)
	return "buckets"
}
