package anchormask_test

import (
	"encoding/binary"
	"fmt"
	subject "github.com/xdlbx/algorithms/intervals/anchor-mask-counter/go"
	"slices"
	"testing"
)

func ExampleCount() {
	fmt.Println(subject.Count([]uint64{98, 102, 300, 399}, 100, 1))
	// Output: 3
}

// A key moves between bins only immediately after its residue. Evaluate direct
// occupancy between crossing events, without using pairs of keys or their gaps.
func occupancy(keys []uint64, w uint64, c int) uint64 {
	events := []uint64{0, w}
	for _, x := range keys {
		events = append(events, x%w+1)
	}
	slices.Sort(events)
	events = slices.Compact(events)
	var count uint64
	for i, p := range events[:len(events)-1] {
		type bucket struct {
			negative bool
			ordinal  uint64
		}
		sizes := make(map[bucket]int)
		good := true
		for _, x := range keys {
			var bin bucket
			if x < p {
				bin.negative = true
			} else {
				bin.ordinal = (x - p) / w
			}
			sizes[bin]++
			if sizes[bin] > c {
				good = false
				break
			}
		}
		if good {
			count += events[i+1] - p
		}
	}
	return count
}

func check(t *testing.T, keys []uint64, w uint64, c int) {
	t.Helper()
	before := slices.Clone(keys)
	got, want := subject.Count(keys, w, c), occupancy(keys, w, c)
	if got != want || !slices.Equal(keys, before) {
		t.Fatalf("keys=%v w=%d c=%d got %d want %d", keys, w, c, got, want)
	}
}

func TestBoundaries(t *testing.T) {
	top := ^uint64(0)
	for _, w := range []uint64{1, 2, 63, 64, 65, 100, 1 << 63, top - 1, top} {
		for _, xs := range [][]uint64{nil, {0}, {top - 1, top}, {0, 0, 1, top}, {98, 102, 300, 399}, {(1 << 63) - 1, 1 << 63, top - 7, top}} {
			for c := 1; c <= 3; c++ {
				check(t, xs, w, c)
			}
		}
	}
}
func TestInvalid(t *testing.T) {
	for _, f := range []func(){func() { subject.Count(nil, 0, 1) }, func() { subject.Count(nil, 1, 0) }, func() { subject.Count(nil, 1, -1) }} {
		func() {
			defer func() {
				if recover() == nil {
					t.Fatal("invalid argument accepted")
				}
			}()
			f()
		}()
	}
}
func FuzzCount(f *testing.F) {
	f.Add([]byte{0, 8, 65, 99, 255}, uint64(65), uint8(1))
	f.Add([]byte{255, 255, 255, 255, 255, 255, 255, 255}, ^uint64(0), uint8(2))
	f.Fuzz(func(t *testing.T, data []byte, w uint64, cap uint8) {
		if len(data) > 384 || w == 0 {
			t.Skip()
		}
		var keys []uint64
		for len(data) > 0 {
			var a [8]byte
			n := copy(a[:], data)
			keys = append(keys, binary.LittleEndian.Uint64(a[:]))
			data = data[n:]
		}
		slices.Sort(keys)
		check(t, keys, w, 1+int(cap)%8)
	})
}

func TestExhaustiveSortedSequences(t *testing.T) {
	alphabet := []uint64{0, 1, 4, 8, 16}
	var walk func([]uint64, int)
	walk = func(xs []uint64, from int) {
		for w := uint64(1); w <= 18; w++ {
			for c := 1; c <= 4; c++ {
				check(t, xs, w, c)
			}
		}
		if len(xs) == 6 {
			return
		}
		for i := from; i < len(alphabet); i++ {
			walk(append(xs, alphabet[i]), i)
		}
	}
	walk(nil, 0)
	// No short witness, intersecting ordinary and wrapping restrictions;
	// an exact endpoint conflict; full local mask with nontrivial population.
	for _, xs := range [][]uint64{{0, 80, 4293, 4373, 10000}, {110, 190, 1250, 1360, 2970}, {98, 102, 300, 399}, {69, 139, 1078, 1180, 1385}} {
		for _, w := range []uint64{64, 97, 100, 175, 4093} {
			check(t, xs, w, 1)
		}
	}
}
func BenchmarkEarlyWrappingWitness(b *testing.B) {
	const w uint64 = 65521
	xs := make([]uint64, 8192)
	xs[0], xs[1] = w-5, w+3
	for i := 2; i < len(xs); i += 2 {
		base := uint64(i) * w
		xs[i], xs[i+1] = base+2000, base+w+1000
	}
	b.ReportAllocs()
	for i := 0; i < b.N; i++ {
		if subject.Count(xs, w, 1) != 8 {
			b.Fatal("oracle")
		}
	}
}

func TestSeveralWrappedExclusionsWithoutWitness(t *testing.T) {
	// Three long pairs each exclude a different interior interval. Their repeated
	// and nested endpoints force the broad-window path to order and merge them.
	check(t, []uint64{800, 1400, 4700, 5350, 8800, 9300}, 1000, 1)
}
