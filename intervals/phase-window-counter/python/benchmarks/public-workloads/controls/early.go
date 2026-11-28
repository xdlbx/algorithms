package main

import phase "github.com/xdlbx/algorithms/intervals/phase-window-counter/go"

func early(xs []uint64, w uint64, c int) uint64 {
	unrestricted := true
	n := len(xs)
	for i := 0; i < n-c; i++ {
		if c <= (n-1-i)/2 && xs[i+2*c]-xs[i] <= w {
			return 0
		}
		if xs[i+c]-xs[i] < w {
			unrestricted = false
		}
	}
	if unrestricted {
		return w
	}
	return phase.Count(xs, w, c)
}
func separated(xs []uint64, w uint64, c int) uint64 {
	limit := len(xs) - c
	for i := 0; i < limit; i++ {
		if xs[i+c]-xs[i] < w {
			return phase.Count(xs, w, c)
		}
	}
	return w
}
func crowded(xs []uint64, w uint64, c int) uint64 {
	if c <= (len(xs)-1)/2 {
		for i := 0; i < len(xs)-2*c; i++ {
			if xs[i+2*c]-xs[i] <= w {
				return 0
			}
		}
	}
	return phase.Count(xs, w, c)
}
