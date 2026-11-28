pub fn count(xs: &[u64], w: u64, c: usize) -> u64 {
    let n = xs.len();
    let mut unrestricted = true;
    for i in 0..n.saturating_sub(c) {
        if c <= (n - 1 - i) / 2 && xs[i + 2 * c] - xs[i] <= w {
            return 0;
        }
        if xs[i + c] - xs[i] < w {
            unrestricted = false;
        }
    }
    if unrestricted {
        w
    } else {
        phase_window_counter::count(xs, w, c)
    }
}
pub fn separated(xs: &[u64], w: u64, c: usize) -> u64 {
    for i in 0..xs.len().saturating_sub(c) {
        if xs[i + c] - xs[i] < w {
            return phase_window_counter::count(xs, w, c);
        }
    }
    w
}
pub fn crowded(xs: &[u64], w: u64, c: usize) -> u64 {
    for i in 0..xs.len().saturating_sub(c.saturating_mul(2)) {
        if xs[i + 2 * c] - xs[i] <= w {
            return 0;
        }
    }
    phase_window_counter::count(xs, w, c)
}
