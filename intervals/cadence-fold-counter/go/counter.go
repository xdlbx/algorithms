// Package cadencefold counts valid integer grid phases for a sorted event sequence.
package cadencefold

import (
	"cmp"
	"math/bits"
	"slices"
)

// Count returns the number of grid phases with capacity-safe bins. Keys must
// be sorted; width and capacity must be positive.
func Count(keys []uint64, width uint64, capacity int) uint64 {
	return fold(keys, width, capacity, true)
}

// Runs folds only contiguous nonincreasing lifted steps, as a comparison.
func Runs(keys []uint64, width uint64, capacity int) uint64 {
	return fold(keys, width, capacity, false)
}

func fold(keys []uint64, w uint64, c int, peaks bool) uint64 {
	if w == 0 || c <= 0 {
		panic("positive width and capacity required")
	}
	if len(keys) <= c {
		return w
	}
	blocked := exclusions{width: w, right: w - 1}
	limit := len(keys) - c
	for lane := 0; lane < min(c, limit); lane++ {
		top := keys[lane]
		var lag, deepest uint64
		for i := lane; i < limit; i += c {
			next := keys[i+c]
			gap := next - keys[i]
			if gap <= w {
				if gap <= lag {
					return 0
				}
				// With gap > lag this sum is less than w for every uint64 width.
				lag += w - gap
				deepest = max(deepest, lag)
			} else if peaks && gap-w <= lag {
				lag -= gap - w
			} else {
				if deepest != 0 && !blocked.add(top, deepest) {
					return 0
				}
				top, lag, deepest = next, 0, 0
			}
		}
		if deepest != 0 && !blocked.add(top, deepest) {
			return 0
		}
	}
	return blocked.finish()
}

type span struct{ left, right uint64 }
type exclusions struct {
	width, left, right, firstKey, firstSize uint64
	active, empty                           bool
	inside                                  []span
}

func (s *exclusions) cut(a, b uint64) {
	if s.empty || b < s.left || a > s.right {
		return
	}
	if a <= s.left {
		if b >= s.right {
			s.empty = true
		} else {
			s.left = b + 1
		}
	} else if b >= s.right {
		s.right = a - 1
	} else {
		s.inside = append(s.inside, span{a, b})
	}
}
func (s *exclusions) arc(key, size uint64) {
	end := key % s.width
	stop := end + 1
	if size <= stop {
		s.cut(stop-size, end)
	} else {
		s.cut(0, end)
		s.cut(s.width-(size-stop), s.width-1)
	}
}
func (s *exclusions) add(key, size uint64) bool {
	if !s.active {
		if s.firstSize == 0 {
			s.firstKey, s.firstSize = key, size
			return true
		}
		s.active = true
		s.arc(s.firstKey, s.firstSize)
	}
	s.arc(key, size)
	return !s.empty
}
func (s *exclusions) finish() uint64 {
	if !s.active {
		return s.width - s.firstSize
	}
	if s.empty {
		return 0
	}
	slices.SortFunc(s.inside, func(a, b span) int {
		if order := cmp.Compare(a.left, b.left); order != 0 {
			return order
		}
		return cmp.Compare(a.right, b.right)
	})
	next := s.left
	var total uint64
	for _, h := range s.inside {
		if h.right < next {
			continue
		}
		if h.left > s.right {
			break
		}
		if h.left > next {
			total += h.left - next
		}
		if h.right >= s.right {
			return total
		}
		next = h.right + 1
	}
	return total + (s.right - next + 1)
}

// Unfolded unions all original c-step exclusions separately.
func Unfolded(keys []uint64, w uint64, c int) uint64 {
	if w == 0 || c <= 0 {
		panic("positive width and capacity required")
	}
	blocked := exclusions{width: w, right: w - 1}
	for i := c; i < len(keys); i++ {
		a := keys[i-c]
		gap := keys[i] - a
		if gap == 0 {
			return 0
		}
		if gap < w && !blocked.add(a, w-gap) {
			return 0
		}
	}
	return blocked.finish()
}
func low(k uint64) uint64 {
	if k == 64 {
		return ^uint64(0)
	}
	return (uint64(1) << k) - 1
}

// Word uses one 64-bit mask for widths it can represent.
func Word(keys []uint64, w uint64, c int) uint64 {
	if w == 0 || c <= 0 {
		panic("positive width and capacity required")
	}
	if w > 64 {
		return Unfolded(keys, w, c)
	}
	mask := low(w)
	for i := c; i < len(keys); i++ {
		a := keys[i-c]
		gap := keys[i] - a
		if gap >= w {
			continue
		}
		if gap == 0 {
			return 0
		}
		stop := a%w + 1
		size := w - gap
		var remove uint64
		if size <= stop {
			remove = low(size) << (stop - size)
		} else {
			remove = low(stop) | (low(size-stop) << (w - (size - stop)))
		}
		mask &^= remove
		if mask == 0 {
			return 0
		}
	}
	return uint64(bits.OnesCount64(mask))
}
