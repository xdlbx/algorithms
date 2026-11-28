package main

import (
	"cmp"
	anchor "github.com/xdlbx/algorithms/intervals/anchor-mask-counter/go"
	phase "github.com/xdlbx/algorithms/intervals/phase-window-counter/go"
	"math/bits"
	"slices"
)

type counter func([]uint64, uint64, int) uint64

var methods = map[string]counter{"anchor-mask": anchor.Count, "phase-window": phase.Count,
	"anchor-scalar":     func(xs []uint64, w uint64, c int) uint64 { return discovery(xs, w, c, scalar) },
	"anchor-difference": func(xs []uint64, w uint64, c int) uint64 { return discovery(xs, w, c, difference) },
	"endpoint-sweep":    sweep, "dense-difference": dense, "bitset": bitset, "direct": direct}

func next(x, w uint64) uint64 {
	r := x % w
	if r == w-1 {
		return 0
	}
	return r + 1
}
func rotate(r, a, w uint64) uint64 {
	if r >= a {
		return r - a
	}
	return w - (a - r)
}

type span struct{ lo, hi uint64 }
type solver func([]uint64, uint64, int, uint64, uint64) uint64

// Match the candidate's fused broad-window discovery for both short-witness controls.
func discovery(keys []uint64, w uint64, c int, solve solver) uint64 {
	if len(keys) <= c {
		return w
	}
	if w <= 64 {
		return solve(keys, w, c, 0, w)
	}
	left, right := uint64(0), w-1
	wrapped := false
	for i := 0; i < len(keys)-c; i++ {
		x, y := keys[i], keys[i+c]
		gap := y - x
		if gap >= w {
			continue
		}
		if gap == 0 {
			return 0
		}
		start := next(x, w)
		if gap <= 64 {
			return solve(keys, w, c, start, gap)
		}
		end := y % w
		if start <= end {
			left, right = max(left, start), min(right, end)
			if left > right {
				return 0
			}
		} else {
			wrapped = true
		}
	}
	if !wrapped {
		return right - left + 1
	}
	var cuts []span
	for i := 0; i < len(keys)-c; i++ {
		x, y := keys[i], keys[i+c]
		if y-x >= w {
			continue
		}
		a, b := next(x, w), y%w
		if a > b {
			l, r := max(left, b+1), min(right, a-1)
			if l <= r {
				cuts = append(cuts, span{l, r})
			}
		}
	}
	slices.SortFunc(cuts, func(a, b span) int { return cmp.Compare(a.lo, b.lo) })
	count, cursor := right-left+1, left
	for _, s := range cuts {
		lo := max(cursor, s.lo)
		if lo <= s.hi {
			count -= s.hi - lo + 1
			cursor = s.hi + 1
		}
	}
	return count
}
func scalar(keys []uint64, w uint64, c int, a, d uint64) uint64 {
	var count uint64
	p := a
	for j := uint64(0); j < d; j++ {
		valid := true
		for i := 0; i < len(keys)-c; i++ {
			x, y := keys[i], keys[i+c]
			gap := y - x
			if gap >= w {
				continue
			}
			r := x % w
			var dist uint64
			if p > r {
				dist = p - r
			} else {
				dist = w - (r - p)
			}
			if dist > gap {
				valid = false
				break
			}
		}
		if valid {
			count++
		}
		if p == w-1 {
			p = 0
		} else {
			p++
		}
	}
	return count
}
func difference(keys []uint64, w uint64, c int, anchor, length uint64) uint64 {
	left, right := uint64(0), length-1
	var delta [65]int
	interior := false
	for i := 0; i < len(keys)-c; i++ {
		x, y := keys[i], keys[i+c]
		gap := y - x
		if gap >= w {
			continue
		}
		if gap == 0 {
			return 0
		}
		a, b := rotate(next(x, w), anchor, w), rotate(y%w, anchor, w)
		if a <= b {
			left, right = max(left, a), min(right, b)
			if left > right {
				return 0
			}
		} else if b < right && left < a {
			if b < left {
				if a > right {
					return 0
				}
				left = a
			} else if a > right {
				right = b
			} else if b+1 < a {
				delta[b+1]++
				delta[a]--
				interior = true
			}
		}
	}
	if !interior {
		return right - left + 1
	}
	var count uint64
	cover := 0
	for j := uint64(0); j <= right; j++ {
		cover += delta[j]
		if j >= left && cover == 0 {
			count++
		}
	}
	return count
}
func sweep(keys []uint64, w uint64, c int) uint64 {
	if len(keys) <= c {
		return w
	}
	starts := make([]uint64, 0, len(keys)-c)
	ends := make([]uint64, 0, len(keys)-c)
	active := 0
	for i := 0; i < len(keys)-c; i++ {
		x, y := keys[i], keys[i+c]
		if x == y {
			return 0
		}
		if y-x >= w {
			continue
		}
		a, b := next(y, w), next(x, w)
		if a > b {
			active++
		}
		starts = append(starts, a)
		ends = append(ends, b)
	}
	slices.Sort(starts)
	slices.Sort(ends)
	var last, count uint64
	for i, j := 0, 0; i < len(starts) || j < len(ends); {
		p := w
		if i < len(starts) {
			p = starts[i]
		}
		if j < len(ends) {
			p = min(p, ends[j])
		}
		if active == 0 {
			count += p - last
		}
		last = p
		for i < len(starts) && starts[i] == p {
			active++
			i++
		}
		for j < len(ends) && ends[j] == p {
			active--
			j++
		}
	}
	if active == 0 {
		count += w - last
	}
	return count
}
func dense(keys []uint64, w uint64, c int) uint64 {
	if len(keys) <= c {
		return w
	}
	delta := make([]int, int(w))
	active := 0
	for i := 0; i < len(keys)-c; i++ {
		x, y := keys[i], keys[i+c]
		if x == y {
			return 0
		}
		if y-x >= w {
			continue
		}
		a, b := next(y, w), next(x, w)
		if a > b {
			active++
		}
		delta[a]++
		delta[b]--
	}
	var count uint64
	for _, x := range delta {
		active += x
		if active == 0 {
			count++
		}
	}
	return count
}
func bitset(keys []uint64, w uint64, c int) uint64 {
	if len(keys) <= c {
		return w
	}
	words := make([]uint64, (w+63)/64)
	for i := range words {
		words[i] = ^uint64(0)
	}
	live := w
	clear := func(lo, end uint64) {
		if lo >= end {
			return
		}
		first, last := lo/64, (end-1)/64
		for k := first; k <= last; k++ {
			mask := ^uint64(0)
			if k == first {
				mask &= ^uint64(0) << (lo % 64)
			}
			if k == last {
				mask &= ^uint64(0) >> (63 - ((end - 1) % 64))
			}
			live -= uint64(bits.OnesCount64(words[k] & mask))
			words[k] &^= mask
		}
	}
	for i := 0; i < len(keys)-c; i++ {
		x, y := keys[i], keys[i+c]
		if x == y {
			return 0
		}
		if y-x >= w {
			continue
		}
		a, b := next(x, w), y%w
		if a <= b {
			clear(0, a)
			clear(b+1, w)
		} else {
			clear(b+1, a)
		}
		if live == 0 {
			return 0
		}
	}
	return live
}
func direct(keys []uint64, w uint64, c int) uint64 {
	if len(keys) <= c {
		return w
	}
	var total uint64
	for p := uint64(0); p < w; p++ {
		var prev uint64
		prevNeg := false
		run := 0
		good := true
		for _, x := range keys {
			neg := x < p
			var bucket uint64
			if !neg {
				bucket = (x - p) / w
			}
			if run > 0 && neg == prevNeg && bucket == prev {
				run++
			} else {
				run = 1
			}
			if run > c {
				good = false
				break
			}
			prev, prevNeg = bucket, neg
		}
		if good {
			total++
		}
	}
	return total
}
