package main

import (
	"math/rand"
	"slices"
	"testing"
)

func TestEveryCounter(t *testing.T) {
	rng := rand.New(rand.NewSource(8085))
	for n := 0; n <= 32; n++ {
		for _, w := range []uint64{1, 2, 31, 63, 64, 65, 103, 257} {
			for c := 1; c <= 4; c++ {
				base := ^uint64(0) - 1000
				xs := make([]uint64, n)
				for i := range xs {
					xs[i] = base + uint64(rng.Intn(1000))
				}
				slices.Sort(xs)
				want := direct(xs, w, c)
				for name, fn := range methods {
					if got := fn(xs, w, c); got != want {
						t.Fatalf("%s: w=%d c=%d xs=%v got %d want %d", name, w, c, xs, got, want)
					}
				}
			}
		}
	}
}
