package peakpair

import (
	"slices"
	"testing"
)

func ground(xs []uint64, w uint64) []Bucket {
	hist := make([]uint64, len(xs)+1)
	for p := uint64(0); p < w; p++ {
		freq := map[uint64]int{}
		neg, peak := 0, 0
		for _, x := range xs {
			if x < p {
				neg++
				peak = max(neg, peak)
				continue
			}
			b := (x - p) / w
			freq[b]++
			peak = max(peak, freq[b])
		}
		hist[peak]++
	}
	return compact(hist)
}
func TestMultisets(t *testing.T) {
	var visit func([]uint64, uint64)
	visit = func(xs []uint64, start uint64) {
		for w := uint64(1); w <= 8; w++ {
			if got, want := Profile(xs, w), ground(xs, w); !slices.Equal(got, want) {
				t.Fatalf("%v w%d: %v vs %v", xs, w, got, want)
			}
		}
		if len(xs) < 6 {
			for x := start; x <= 7; x++ {
				visit(append(xs, x), x)
			}
		}
	}
	visit(nil, 0)
}
func TestUint64AndSectors(t *testing.T) {
	m := ^uint64(0)
	var spread []uint64
	for i := uint64(0); i < 80; i++ {
		spread = append(spread, i*i+3*i)
	}
	for _, xs := range [][]uint64{{m - 20, m - 6, m - 6, m}, {0, 0, m - 120, m - 10, m - 1, m}, spread} {
		for _, w := range []uint64{1, 63, 64, 65, 127, 199} {
			if !slices.Equal(Profile(xs, w), ground(xs, w)) {
				t.Fatal(xs, w)
			}
		}
	}
	if !slices.Equal(Profile([]uint64{0, m - 1}, m), []Bucket{{1, m - 1}, {2, 1}}) {
		t.Fatal("uint64 maximum width")
	}
}
func TestInvalid(t *testing.T) {
	defer func() {
		if recover() == nil {
			t.Fatal("expected panic")
		}
	}()
	Profile(nil, 0)
}
