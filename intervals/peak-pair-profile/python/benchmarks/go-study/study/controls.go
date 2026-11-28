// Study-only entry points. Compile these against an exact copy of the public package.
package peakpair

import (
	"cmp"
	"slices"
	"sort"
)

type Method func([]uint64, uint64) []Bucket

func ControlMethods() map[string]Method {
	return map[string]Method{
		"rank-sectors": Profile, "rank-global": global, "aligned-prune": func(x []uint64, w uint64) []Bucket { return aligned(x, w, true) },
		"all-pairs":   func(x []uint64, w uint64) []Bucket { return aligned(x, w, false) },
		"point-sweep": points, "folded-envelope": envelope, "threshold-windows": windows, "isolated-cluster": isolated,
		"static-bin-table": static, "physical": direct,
		"dense-rank":  func(x []uint64, w uint64) []Bucket { return raster(x, w, false) },
		"dense-freq8": func(x []uint64, w uint64) []Bucket { return raster(x, w, true) },
	}
}
func global(x []uint64, w uint64) []Bucket {
	if len(x) == 0 {
		return []Bucket{{0, w}}
	}
	lo := seed(x, w)
	return kernel(x, w, ranked(x, w, lo), lo, 1)
}
func aligned(x []uint64, w uint64, prune bool) []Bucket {
	gs := groups(x, w)
	lo := 0
	if prune {
		for _, g := range gs {
			lo = max(lo, (g.size()+1)/2)
		}
	}
	p := []pair{}
	for i := 1; i < len(gs); i++ {
		if gs[i-1].size()+gs[i].size() > lo {
			p = append(p, pair{gs[i-1], gs[i]})
		}
	}
	return kernel(x, w, p, lo, 1)
}
func windows(x []uint64, w uint64) []Bucket {
	if len(x) == 0 {
		return []Bucket{{0, w}}
	}
	lo := seed(x, w)
	ps := []pair{}
	seen := false
	var last uint64
	for i := 0; i < len(x)-lo; i++ {
		if x[i+lo]-x[i] >= w {
			continue
		}
		b := x[i] - x[i]%w
		if seen && b == last {
			continue
		}
		g := alignedGroup(x, b, w)
		if !seen || b-last != w {
			a := group{}
			if b >= w {
				a = alignedGroup(x, b-w, w)
			}
			if a.size()+g.size() > lo {
				ps = append(ps, pair{a, g})
			}
		}
		a := group{}
		if b <= ^uint64(0)-w {
			a = alignedGroup(x, b+w, w)
		}
		if g.size()+a.size() > lo {
			ps = append(ps, pair{g, a})
		}
		seen = true
		last = b
	}
	return kernel(x, w, ps, lo, 1)
}
func points(x []uint64, w uint64) []Bucket {
	if len(x) == 0 {
		return []Bucket{{0, w}}
	}
	type event struct {
		p  uint64
		id int
	}
	events := make([]event, 0, len(x))
	levels := []int{0}
	var prev uint64
	for i, v := range x {
		r := v % w
		b := v - r
		if i == 0 || prev != b {
			if i > 0 && b-prev != w {
				levels = append(levels, 0)
			}
			levels = append(levels, 0)
			prev = b
		}
		id := len(levels) - 1
		levels[id]++
		if r < w-1 {
			events = append(events, event{r + 1, id})
		}
	}
	freq := make([]int, len(x)+1)
	top := 0
	for _, n := range levels {
		freq[n]++
		top = max(top, n)
	}
	slices.SortFunc(events, func(a, b event) int { return cmp.Compare(a.p, b.p) })
	h := make([]uint64, len(x)+1)
	prev = 0
	for i := 0; i < len(events); {
		p := events[i].p
		h[top] += p - prev
		for i < len(events) && events[i].p == p {
			j := events[i].id
			freq[levels[j]]--
			levels[j]--
			freq[levels[j]]++
			freq[levels[j-1]]--
			levels[j-1]++
			freq[levels[j-1]]++
			top = max(top, levels[j-1])
			i++
		}
		for freq[top] == 0 {
			top--
		}
		prev = p
	}
	h[top] += w - prev
	return compact(h)
}
func direct(x []uint64, w uint64) []Bucket {
	h := make([]uint64, len(x)+1)
	for p := uint64(0); p < w; p++ {
		top, run := 0, 0
		var old uint64
		var prevNeg bool
		for _, v := range x {
			neg := v < p
			var b uint64
			if !neg {
				b = (v - p) / w
			}
			if run > 0 && neg == prevNeg && b == old {
				run++
			} else {
				run = 1
			}
			prevNeg = neg
			old = b
			top = max(top, run)
		}
		h[top]++
	}
	return compact(h)
}
func only(x []uint64, w uint64) []Bucket {
	n := len(x)
	h := make([]uint64, n+1)
	h[n] = w - (x[n-1] - x[0])
	for i := 1; i < n; i++ {
		h[max(i, n-i)] += x[i] - x[i-1]
	}
	return compact(h)
}
func isolated(x []uint64, w uint64) []Bucket {
	n := len(x)
	if n <= 1 || x[n-1] == x[0] {
		return []Bucket{{n, w}}
	}
	if x[n-1]-x[0] < w {
		return only(x, w)
	}
	best, second, start, stop := 0, 0, 0, 0
	for i := 0; i < n; {
		j := i + 1
		for j < n && x[j]-x[j-1] < w {
			j++
		}
		if j-i > best {
			second = best
			best = j - i
			start = i
			stop = j
		} else {
			second = max(second, j-i)
		}
		i = j
	}
	if best == 1 {
		return []Bucket{{1, w}}
	}
	if second <= (best+1)/2 && x[stop-1]-x[start] < w {
		return only(x[start:stop], w)
	}
	return points(x, w)
}
func static(x []uint64, w uint64) []Bucket {
	if len(x) == 0 {
		return []Bucket{{0, w}}
	}
	if w > 4096 {
		return points(x, w)
	}
	gs := groups(x, w)
	if len(gs) > 4_000_000/int(w) {
		return points(x, w)
	}
	old, cur, peaks := make([]int, w), make([]int, w), make([]int, w)
	size := 0
	for _, g := range gs {
		clear(cur)
		for _, v := range x[g.start:g.end] {
			r := v - g.base + 1
			if r < w {
				cur[r]++
			}
		}
		rank := 0
		for i := range cur {
			rank += cur[i]
			cur[i] = rank
			peaks[i] = max(peaks[i], size-old[i]+rank)
		}
		size = g.size()
		cur, old = old, cur
	}
	h := make([]uint64, slices.Max(peaks)+1)
	for _, v := range peaks {
		h[v]++
	}
	return compact(h)
}
func raster(x []uint64, w uint64, frequency bool) []Bucket {
	if len(x) == 0 {
		return []Bucket{{0, w}}
	}
	base := x[0]
	span := x[len(x)-1] - base
	if span >= 4_000_000 || w >= 4_000_000 || uint64(len(x)) > 1<<32-1 {
		return points(x, w)
	}
	size := divideUp(span+2, w) * w
	if size > 4_000_000 || size > 16*uint64(len(x))+256 {
		return points(x, w)
	}
	cdf := make([]uint32, size)
	if frequency {
		step := len(x) / 8
		for i := 0; i < step; i++ {
			for k := 0; k < 8; k++ {
				cdf[x[k*step+i]-base+1]++
			}
		}
		for _, v := range x[8*step:] {
			cdf[v-base+1]++
		}
		for i := 1; i < len(cdf); i++ {
			cdf[i] += cdf[i-1]
		}
	} else {
		for i, v := range x {
			cdf[v-base+1] = uint32(i + 1)
		}
		var prior uint32
		for i, v := range cdf {
			prior = max(prior, v)
			cdf[i] = prior
		}
	}
	z := int(w)
	best := slices.Clone(cdf[:z])
	for i := z; i < len(cdf); i += z {
		a, b := cdf[i-z:i], cdf[i:i+z]
		for j := range best {
			best[j] = max(best[j], b[j]-a[j])
		}
	}
	for j, v := range cdf[len(cdf)-z:] {
		best[j] = max(best[j], uint32(len(x))-v)
	}
	h := make([]uint64, int(slices.Max(best))+1)
	for _, v := range best {
		h[v]++
	}
	return compact(h)
}
func root(parent []int, i int) int {
	for parent[i] != i {
		parent[i] = parent[parent[i]]
		i = parent[i]
	}
	return i
}
func envelope(x []uint64, w uint64) []Bucket {
	if len(x) == 0 {
		return []Bucket{{0, w}}
	}
	base := x[0]
	if x[len(x)-1]-base >= ^uint64(0)-w {
		return points(x, w)
	}
	left, top := 0, 0
	for i, v := range x {
		for v-x[left] >= w {
			left++
		}
		top = max(top, i-left+1)
	}
	lo := (top + 1) / 2
	if lo == top {
		return []Bucket{{top, w}}
	}
	type run struct {
		h    int
		a, b uint64
	}
	runs := []run{}
	a, b, h := 0, 0, 0
	var prev, key uint64
	for a < len(x) || b < len(x) {
		o, c := ^uint64(0), ^uint64(0)
		if a < len(x) {
			o = x[a] - base
		}
		if b < len(x) {
			c = x[b] - base + w
		}
		t := min(o, c)
		if h > lo {
			d := t - prev
			r := key % w
			if d <= w-r {
				if d > 0 {
					runs = append(runs, run{h, r, r + d})
				}
			} else {
				runs = append(runs, run{h, r, w}, run{h, 0, d - (w - r)})
			}
		}
		if o == t {
			key = x[a] - base
		} else {
			key = x[b] - base
		}
		if o == t {
			v := x[a]
			for a < len(x) && x[a] == v {
				a++
				h++
			}
		}
		if c == t {
			v := x[b]
			for b < len(x) && x[b] == v {
				b++
				h--
			}
		}
		prev = t
	}
	if len(runs) == 0 {
		return []Bucket{{lo, w}}
	}
	slices.SortFunc(runs, func(a, b run) int { return cmp.Compare(b.h, a.h) })
	dense := w <= 65536 && w <= uint64(2*len(runs)+1024)
	axis := []uint64{}
	var size int
	if dense {
		size = int(w)
	} else {
		axis = append(axis, 0, w)
		for _, v := range runs {
			axis = append(axis, v.a, v.b)
		}
		slices.Sort(axis)
		axis = slices.Compact(axis)
		size = len(axis) - 1
	}
	p := make([]int, size+1)
	for i := range p {
		p[i] = i
	}
	histo := make([]uint64, top+1)
	histo[lo] = w
	for _, v := range runs {
		var i, j int
		if dense {
			i, j = int(v.a), int(v.b)
		} else {
			i = sort.Search(len(axis), func(i int) bool { return axis[i] >= v.a })
			j = sort.Search(len(axis), func(i int) bool { return axis[i] >= v.b })
		}
		i = root(p, i)
		for i < j {
			d := uint64(1)
			if !dense {
				d = axis[i+1] - axis[i]
			}
			histo[v.h] += d
			histo[lo] -= d
			p[i] = root(p, i+1)
			i = p[i]
		}
	}
	return compact(histo)
}
