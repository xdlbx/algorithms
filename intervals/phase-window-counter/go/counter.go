// Package phasewindow counts the valid phases of an integer grid.
package phasewindow

import (
	"cmp"
	"slices"
)

// Count returns the number of offsets in [0,width) whose width-wide grid
// bins each contain at most capacity keys. Keys must be sorted in ascending
// unsigned order. Count panics on zero width or nonpositive capacity.
func Count(keys []uint64, width uint64, capacity int) uint64 {
	if width == 0 || capacity < 1 {
		panic("grid width and capacity must be positive")
	}
	windows := len(keys) - capacity
	if windows <= 0 {
		return width
	}
	left, right := uint64(0), width-1
	wrapped := false
	for i := 0; i < windows; i++ {
		x, y := keys[i], keys[i+capacity]
		gap := y - x
		if gap >= width {
			continue
		}
		if gap == 0 {
			return 0
		}
		start := next(x, width)
		end := y % width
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
	return finish(keys, width, capacity, left, right)
}

type interval struct{ low, high uint64 }

func next(x, w uint64) uint64 {
	r := x % w
	if r == w-1 {
		return 0
	}
	return r + 1
}

// finish merges clipped gaps in the surviving ordinary phase interval.
func finish(keys []uint64, w uint64, c int, left, right uint64) uint64 {
	var gaps []interval
	for i := 0; i < len(keys)-c; i++ {
		x, y := keys[i], keys[i+c]
		if y-x >= w {
			continue
		}
		start, end := next(x, w), y%w
		if start > end {
			a, b := max(left, end+1), min(right, start-1)
			if a <= b {
				gaps = append(gaps, interval{a, b})
			}
		}
	}
	slices.SortFunc(gaps, func(a, b interval) int { return cmp.Compare(a.low, b.low) })
	valid, cursor := right-left+1, left
	for _, g := range gaps {
		low := max(cursor, g.low)
		if low <= g.high {
			valid -= g.high - low + 1
			cursor = g.high + 1
		}
	}
	return valid
}
