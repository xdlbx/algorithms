package peakpair

import (
	"slices"
	"testing"
)

func TestStudyFamilies(t *testing.T) {
	methods := ControlMethods()
	var visit func([]uint64, uint64)
	visit = func(x []uint64, start uint64) {
		for w := uint64(1); w <= 8; w++ {
			expect := ground(x, w)
			for name, method := range methods {
				if got := method(x, w); !slices.Equal(got, expect) {
					t.Fatalf("%s %v %d %v %v", name, x, w, got, expect)
				}
			}
		}
		if len(x) < 5 {
			for v := start; v <= 7; v++ {
				visit(append(x, v), v)
			}
		}
	}
	visit(nil, 0)
	last := ^uint64(0)
	for _, x := range [][]uint64{{last - 9, last - 2, last - 1, last}, {0, last, last}, {0, 5, 7, 45, 47, 89, 90, 101, 102}} {
		for _, w := range []uint64{63, 64, 65} {
			expect := ground(x, w)
			for name, m := range methods {
				if !slices.Equal(m(x, w), expect) {
					t.Fatal(name, x, w)
				}
			}
		}
	}
}
