package exactslot_test

import (
	"encoding/binary"
	"fmt"
	subject "github.com/xdlbx/algorithms/sorting/exact-slot-sort/go"
	"slices"
	"testing"
)

func ExampleSort() {
	keys := []uint64{15, 0, 9, 5}
	subject.Sort(keys)
	fmt.Println(keys)
	// Output: [0 5 9 15]
}

func check(t *testing.T, keys []uint64) string {
	t.Helper()
	copyOfInput := slices.Clone(keys)
	want := slices.Clone(keys)
	// Independent insertion oracle for the short unit/fuzz cases.
	for i := 1; i < len(want); i++ {
		x, j := want[i], i
		for j > 0 && x < want[j-1] {
			want[j] = want[j-1]
			j--
		}
		want[j] = x
	}
	route := subject.Sort(copyOfInput)
	if !slices.Equal(copyOfInput, want) {
		t.Fatalf("route %s input %v: got %v want %v", route, keys, copyOfInput, want)
	}
	return route
}

func TestRoutesAndEdges(t *testing.T) {
	for _, keys := range [][]uint64{nil, {}, {0}, {^uint64(0)}} {
		if got := check(t, keys); got != "trivial" {
			t.Fatal(got)
		}
	}
	if got := check(t, []uint64{24, 0, 16, 8}); got != "placed" {
		t.Fatal(got)
	}
	if got := check(t, []uint64{24, 0, 8, 9}); got != "collision_fallback" {
		t.Fatalf("collision witness: %s", got)
	}
	check(t, []uint64{1 << 63, ^uint64(0), 0, 1, (1 << 63) - 1, 1 << 63})
}

func FuzzSort(f *testing.F) {
	for _, sample := range [][]byte{nil, {0, 0, 0, 0, 0, 0, 0, 0}, {255, 0, 1, 63, 128, 1, 255, 3, 1, 2, 3, 4, 5, 6, 7, 8}} {
		f.Add(sample)
	}
	f.Fuzz(func(t *testing.T, data []byte) {
		if len(data) > 2048 {
			t.Skip()
		}
		keys := make([]uint64, 0, (len(data)+7)/8)
		for len(data) > 0 {
			var word [8]byte
			k := copy(word[:], data)
			keys = append(keys, binary.LittleEndian.Uint64(word[:]))
			data = data[k:]
		}
		check(t, keys)
		for i := range keys {
			keys[i] &= 15
		}
		check(t, keys)
	})
}

func TestAllShortSequences(t *testing.T) {
	alphabet := []uint64{0, 1, 8, 1 << 63, ^uint64(0)}
	var walk func([]uint64)
	walk = func(xs []uint64) {
		check(t, xs)
		if len(xs) == 6 {
			return
		}
		for _, v := range alphabet {
			walk(append(xs, v))
		}
	}
	walk(nil)
}
func BenchmarkAlignedStrata(b *testing.B) {
	original := make([]uint64, 4096)
	// An odd multiplier permutes these 4096 cells.
	for i := range original {
		cell := (i * 1973) & 4095
		original[i] = (1 << 63) + uint64(cell)*4096 + uint64((cell*1351)&4095)
	}
	work := make([]uint64, len(original))
	b.ReportAllocs()
	for i := 0; i < b.N; i++ {
		copy(work, original)
		subject.Sort(work)
	}
}
