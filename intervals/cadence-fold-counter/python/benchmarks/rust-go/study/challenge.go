package cadencefold

// Study-only strongest-control pair, sharing the canonical union backend.
func Progression(keys []uint64, w uint64, c int, fallback func([]uint64, uint64, int) uint64) uint64 {
	n := len(keys)
	if n <= c {
		return w
	}
	gap := keys[c] - keys[0]
	if gap == 0 {
		return 0
	}
	prefix := c + min(n-c, 9)
	for i := c + 1; i < prefix; i++ {
		if keys[i]-keys[i-c] != gap {
			return fallback(keys, w, c)
		}
	}
	var mismatch uint64
	for i := prefix; i < n; i++ {
		mismatch |= (keys[i] - keys[i-c]) ^ gap
	}
	if mismatch != 0 {
		return fallback(keys, w, c)
	}
	if gap >= w {
		return w
	}
	miss := w - gap
	maximum := (w - 1) / miss
	blocked := exclusions{width: w, right: w - 1}
	for r := 0; r < min(c, n-c); r++ {
		edges := uint64((n - 1 - r) / c)
		if edges > maximum || !blocked.add(keys[r], edges*miss) {
			return 0
		}
	}
	return blocked.finish()
}
func Drawdown(keys []uint64, w uint64, c int, fallback func([]uint64, uint64, int) uint64) uint64 {
	if len(keys) <= c {
		return w
	}
	limit := len(keys) - c
	for r := 0; r < min(c, limit); r++ {
		var lag uint64
		for i := r; i < limit; i += c {
			gap := keys[i+c] - keys[i]
			if gap <= w {
				if gap <= lag {
					return 0
				}
				lag += w - gap
			} else {
				lag -= min(lag, gap-w)
			}
		}
	}
	return fallback(keys, w, c)
}
