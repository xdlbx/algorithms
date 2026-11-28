/// Study-only challenger appended to the disposable study crate, to share
/// the exact same union implementation while evaluating uniform c-step gaps.
pub fn progression(keys: &[u64], w: u64, c: usize, fallback: fn(&[u64], u64, usize) -> u64) -> u64 {
    if keys.len() <= c {
        return w;
    }
    let gap = keys[c] - keys[0];
    if gap == 0 {
        return 0;
    }
    let prefix = keys.len().min(c.saturating_add(9));
    for i in c + 1..prefix {
        if keys[i] - keys[i - c] != gap {
            return fallback(keys, w, c);
        }
    }
    let mut mismatch = 0;
    for i in prefix..keys.len() {
        mismatch |= (keys[i] - keys[i - c]) ^ gap
    }
    if mismatch != 0 {
        return fallback(keys, w, c);
    }
    if gap >= w {
        return w;
    }
    let miss = w - gap;
    let max_edges = (w - 1) / miss;
    let mut holes = Exclusions::new(w);
    for r in 0..c.min(keys.len() - c) {
        let edges = ((keys.len() - 1 - r) / c) as u64;
        if edges > max_edges || !holes.add(keys[r], edges * miss) {
            return 0;
        }
    }
    holes.finish()
}
pub fn drawdown(keys: &[u64], w: u64, c: usize, fallback: fn(&[u64], u64, usize) -> u64) -> u64 {
    if keys.len() <= c {
        return w;
    }
    let limit = keys.len() - c;
    for r in 0..c.min(limit) {
        let mut lag = 0;
        for i in (r..limit).step_by(c) {
            let gap = keys[i + c] - keys[i];
            if gap <= w {
                if gap <= lag {
                    return 0;
                }
                lag += w - gap;
            } else {
                lag = lag.saturating_sub(gap - w);
            }
        }
    }
    fallback(keys, w, c)
}
