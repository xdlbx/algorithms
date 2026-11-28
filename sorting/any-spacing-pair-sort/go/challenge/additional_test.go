package main

import (
	"slices"
	"testing"
)

func TestControlsAgainstUnsignedOrder(t *testing.T) { testControls() }

func TestBitmapRoutes(t *testing.T) {
	max := ^uint64(0)
	cases := []struct {
		input []uint64
		route string
	}{
		{nil, "trivial"},
		{[]uint64{max, max - 1, max - 2}, "bitmap"},
		{[]uint64{max, max - 1, max}, "duplicate_fallback"},
		{[]uint64{max, 0, 1}, "range_fallback"},
	}
	for _, tc := range cases {
		keys := slices.Clone(tc.input)
		want := slices.Clone(tc.input)
		slices.Sort(want)
		if got := presenceBitmap(keys); got != tc.route || !slices.Equal(keys, want) {
			t.Fatalf("got %s %v; want %s %v", got, keys, tc.route, want)
		}
	}
}
