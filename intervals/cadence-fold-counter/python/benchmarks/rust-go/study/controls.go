package main

import (
	cadence "github.com/xdlbx/algorithms/intervals/cadence-fold-counter/go"
	phase "github.com/xdlbx/algorithms/intervals/phase-window-counter/go"
)

func init() {
	methods["uniform-progression"] = func(x []uint64, w uint64, c int) uint64 { return cadence.Progression(x, w, c, phase.Count) }
	methods["drawdown-proof"] = func(x []uint64, w uint64, c int) uint64 { return cadence.Drawdown(x, w, c, phase.Count) }
	methods["record-peak"] = cadence.Count
	methods["cadence-fold"] = cadence.Runs
	methods["no-fold-union"] = cadence.Unfolded
	methods["word-mask"] = cadence.Word
	methods["paired-probe"] = pairedProbe
}
func pairedProbe(keys []uint64, w uint64, c int) uint64 {
	if len(keys) <= c {
		return w
	}
	separated := true
	for i := c; i < len(keys); i++ {
		if keys[i]-keys[i-c] < w {
			separated = false
			break
		}
	}
	if separated {
		return w
	}
	for k := 2; k <= 64 && k <= (len(keys)-1)/c; k *= 2 {
		factor := uint64(k - 1)
		span := ^uint64(0)
		if w <= span/factor {
			span = w * factor
		}
		step := k * c
		for i := step; i < len(keys); i++ {
			if keys[i]-keys[i-step] <= span {
				return 0
			}
		}
	}
	return phase.Count(keys, w, c)
}
