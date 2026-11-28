package cadencefold

import "testing"

// Derive floor((x-p)/w) up to a constant of one without signed or unsigned overflow.
func groundTruth(xs []uint64, w uint64, c int) uint64 {
	var total uint64
	for p := uint64(0); p < w; p++ {
		seen := map[uint64]int{}
		negative := 0
		good := true
		for _, x := range xs {
			if x < p {
				negative++
				if negative > c {
					good = false
					break
				}
				continue
			}
			rank := (x - p) / w
			seen[rank]++
			if seen[rank] > c {
				good = false
				break
			}
		}
		if good {
			total++
		}
	}
	return total
}
func check(t *testing.T, xs []uint64, w uint64, c int, expected uint64) {
	for _, f := range []func([]uint64, uint64, int) uint64{Count, Runs, Unfolded, Word} {
		if got := f(xs, w, c); got != expected {
			t.Fatalf("%v w=%d c=%d: got %d, want %d", xs, w, c, got, expected)
		}
	}
}
func TestEverySmallMultiset(t *testing.T) {
	var visit func([]uint64, uint64)
	visit = func(xs []uint64, start uint64) {
		for w := uint64(1); w <= 8; w++ {
			for c := 1; c <= 4; c++ {
				check(t, xs, w, c, groundTruth(xs, w, c))
			}
		}
		if len(xs) < 5 {
			for x := start; x <= 5; x++ {
				visit(append(xs, x), x)
			}
		}
	}
	visit(nil, 0)
}
func TestExtremeQueries(t *testing.T) {
	m := ^uint64(0)
	for _, xs := range [][]uint64{{0, 3, 7, 11}, {m - 11, m - 8, m - 4, m}, {0, 2, 12, 15}, {2, 2, m - 1, m}} {
		for _, w := range []uint64{1, 7, 63, 64, 65, 127} {
			for c := 1; c <= 5; c++ {
				check(t, xs, w, c, groundTruth(xs, w, c))
			}
		}
	}
	check(t, []uint64{0, m}, m, 1, m)
	check(t, []uint64{1, m}, m, 1, m-1)
	check(t, []uint64{0, 0, m}, m, 1, 0)
	check(t, []uint64{m - 2, m - 1, m}, m, 2, 2)
}
func TestInvalidParameters(t *testing.T) {
	for _, q := range []struct {
		w uint64
		c int
	}{{0, 1}, {1, 0}, {1, -1}} {
		func() {
			defer func() {
				if recover() == nil {
					t.Error("expected invalid-parameter panic")
				}
			}()
			Count(nil, q.w, q.c)
		}()
	}
}
