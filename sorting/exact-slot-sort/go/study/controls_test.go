package main

import (
	"math/rand"
	"slices"
	"testing"
)

func TestEverySorter(t *testing.T) {
	rng := rand.New(rand.NewSource(6093))
	for n := 0; n <= 72; n++ {
		for _, shift := range []uint{0, 1, 8, 31, 63} {
			keys := make([]uint64, n)
			for i := range keys {
				keys[i] = (rng.Uint64() << shift) | 1
			}
			want := slices.Clone(keys)
			slices.Sort(want)
			for _, method := range methods {
				x := slices.Clone(keys)
				method.sort(x)
				if !slices.Equal(x, want) {
					t.Fatalf("%s: n=%d shift=%d", method.name, n, shift)
				}
			}
		}
	}
}
