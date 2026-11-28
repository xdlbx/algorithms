// Package peakpair computes the sparse distribution of peak bucket load over
// every integer offset of a fixed-width grid.
package peakpair

import (
	"cmp"
	"slices"
	"sort"
)

// Bucket is one nonempty entry of the distribution.
type Bucket struct {
	Peak   int
	Phases uint64
}
type group struct {
	start, end int
	base       uint64
}

func (g group) size() int { return g.end - g.start }
func (g group) before(xs []uint64, p uint64) int {
	return g.start + sort.Search(g.size(), func(i int) bool { return xs[g.start+i]-g.base >= p })
}

type pair struct{ a, b group }

func boundedAdd(a, b uint64) uint64 {
	if ^uint64(0)-a < b {
		return ^uint64(0)
	}
	return a + b
}
func lower(xs []uint64, x uint64) int {
	return sort.Search(len(xs), func(i int) bool { return xs[i] >= x })
}
func upper(xs []uint64, x uint64) int {
	return sort.Search(len(xs), func(i int) bool { return xs[i] > x })
}
func alignedGroup(xs []uint64, b, w uint64) group {
	return group{lower(xs, b), upper(xs, boundedAdd(b, w-1)), b}
}
func divideUp(n, d uint64) uint64 {
	q := n / d
	if n%d != 0 {
		q++
	}
	return q
}
func mark(size, t, parts int) int { return size/parts*t + size%parts*t/parts }
func density(m int, span, w uint64) int {
	d := divideUp(span, w)
	if d >= uint64(m) {
		return 1
	}
	return int(divideUp(uint64(m), d+1))
}
func seed(xs []uint64, w uint64) int {
	n := len(xs)
	l := 1
	m := min(n, 17)
	for j := 0; j < m; j++ {
		x := xs[mark(n-1, j, max(1, m-1))]
		b := x - x%w
		l = max(l, (alignedGroup(xs, b, w).size()+1)/2, upper(xs, x)-lower(xs, x))
	}
	for size := 4; size < n; {
		for j := 0; j < 17; j++ {
			i := mark(n-size, j, 16)
			l = max(l, density(size, xs[i+size-1]-xs[i], w))
		}
		if size > n/4 {
			break
		}
		size *= 4
	}
	return max(l, density(n, xs[n-1]-xs[0], w))
}
func ranked(xs []uint64, w uint64, floor int) []pair {
	pairs := []pair{}
	var last uint64
	seen := false
	for i := floor; i < len(xs); i += floor + 1 {
		b := xs[i] - xs[i]%w
		if seen && b == last {
			continue
		}
		curr := alignedGroup(xs, b, w)
		if !seen || b-last != w {
			var a group
			if b >= w {
				a = alignedGroup(xs, b-w, w)
			}
			if a.size()+curr.size() > floor {
				pairs = append(pairs, pair{a, curr})
			}
		}
		var right group
		if b <= ^uint64(0)-w {
			right = alignedGroup(xs, b+w, w)
		}
		if curr.size()+right.size() > floor {
			pairs = append(pairs, pair{curr, right})
		}
		last, seen = b, true
	}
	return pairs
}
func groups(xs []uint64, w uint64) []group {
	out := []group{{}}
	var prev uint64
	for i := 0; i < len(xs); {
		b := xs[i] - xs[i]%w
		if i > 0 && b-prev != w {
			out = append(out, group{})
		}
		end := boundedAdd(b, w-1)
		j := i + 1
		for j < len(xs) && xs[j] <= end {
			j++
		}
		out = append(out, group{i, j, b})
		prev = b
		i = j
	}
	return append(out, group{})
}
func compact(hist []uint64) []Bucket {
	result := make([]Bucket, 0)
	for h, d := range hist {
		if d > 0 {
			result = append(result, Bucket{h, d})
		}
	}
	return result
}

type focus struct {
	pair
	i, j, iEnd, jEnd, upper int
}
type change struct {
	p          uint64
	id, height int
}

func split(w, parts, k uint64) uint64 { return w/parts*k + w%parts*k/parts }
func kernel(xs []uint64, w uint64, pairs []pair, floor int, parts uint64) []Bucket {
	if len(pairs) == 0 {
		return []Bucket{{floor, w}}
	}
	bound := floor
	for _, s := range pairs {
		bound = max(bound, s.a.size()+s.b.size())
	}
	hist := make([]uint64, bound+1)
	parts = min(parts, w)
	for sector := uint64(0); sector < parts; sector++ {
		start, stop := split(w, parts, sector), split(w, parts, sector+1)
		local := floor
		kept := make([]focus, 0, len(pairs))
		for _, s := range pairs {
			i, j := s.a.before(xs, start), s.b.before(xs, start)
			ie, je := s.a.before(xs, stop-1), s.b.before(xs, stop-1)
			local = max(local, s.a.end-ie+j-s.b.start)
			up := s.a.end - i + je - s.b.start
			if up > local {
				kept = append(kept, focus{s, i, j, ie, je, up})
			}
		}
		events := []change{}
		heights := make([]int, 0, len(kept))
		freq := make([]int, bound+1)
		peak := local
		for _, v := range kept {
			if v.upper <= local {
				continue
			}
			i, j := v.i, v.j
			h := v.a.end - i + j - v.b.start
			old := max(h, local)
			heights = append(heights, old)
			id := len(heights) - 1
			freq[old]++
			peak = max(peak, old)
			for i < v.iEnd || j < v.jEnd {
				a, b := ^uint64(0), ^uint64(0)
				if i < v.iEnd {
					a = xs[i] - v.a.base
				}
				if j < v.jEnd {
					b = xs[j] - v.b.base
				}
				r := min(a, b)
				for i < v.iEnd && xs[i]-v.a.base == r {
					i++
					h--
				}
				for j < v.jEnd && xs[j]-v.b.base == r {
					j++
					h++
				}
				next := max(h, local)
				if next != old {
					events = append(events, change{r + 1, id, next})
					old = next
				}
			}
		}
		slices.SortFunc(events, func(a, b change) int { return cmp.Compare(a.p, b.p) })
		prev := start
		for i := 0; i < len(events); {
			p := events[i].p
			hist[peak] += p - prev
			for i < len(events) && events[i].p == p {
				e := events[i]
				freq[heights[e.id]]--
				freq[e.height]++
				heights[e.id] = e.height
				peak = max(peak, e.height)
				i++
			}
			for peak > local && freq[peak] == 0 {
				peak--
			}
			prev = p
		}
		hist[peak] += stop - prev
	}
	return compact(hist)
}

// Profile returns (peak, number of origins) pairs in ascending peak order for
// sorted timestamps. Duplicates retain their multiplicity. Width must be positive.
func Profile(xs []uint64, width uint64) []Bucket {
	if width == 0 {
		panic("width must be positive")
	}
	if len(xs) == 0 {
		return []Bucket{{0, width}}
	}
	floor := seed(xs, width)
	p := ranked(xs, width, floor)
	parts := uint64(1)
	if len(p) > 3 && width >= 64 {
		parts = 8
	}
	return kernel(xs, width, p, floor, parts)
}
