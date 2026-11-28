//! Count admissible integer phases for sorted unsigned 64-bit keys.
#[inline]
pub fn next_residue(x: u64, w: u64) -> u64 {
    let r = x % w;
    if r == w - 1 {
        0
    } else {
        r + 1
    }
}

/// `keys` must already be nondecreasing. Width and capacity must be positive.
pub fn count(keys: &[u64], w: u64, cap: usize) -> u64 {
    assert!(w != 0 && cap != 0, "positive width and capacity required");
    if keys.len() <= cap {
        return w;
    }
    let (mut left, mut right) = (0, w - 1);
    let mut nwrap = 0;
    for (&x, &y) in keys.iter().zip(&keys[cap..]) {
        let gap = y - x;
        if gap == 0 {
            return 0;
        }
        if gap >= w {
            continue;
        }
        let (a, b) = (next_residue(x, w), y % w);
        if a <= b {
            left = left.max(a);
            right = right.min(b);
            if left > right {
                return 0;
            }
        } else {
            nwrap += 1;
        }
    }
    let window = right - left + 1;
    if nwrap == 0 {
        return window;
    }
    let mut exclusions = Vec::with_capacity(nwrap);
    for (&x, &y) in keys.iter().zip(&keys[cap..]) {
        if y - x >= w {
            continue;
        }
        let (a, b) = (next_residue(x, w), y % w);
        if a > b {
            let lo = left.max(b + 1);
            let hi = right.min(a - 1);
            if lo <= hi {
                exclusions.push((lo, hi));
            }
        }
    }
    if exclusions.is_empty() {
        return window;
    }
    exclusions.sort_unstable();
    let (mut lo, mut hi) = exclusions[0];
    let mut removed = 0;
    for &(a, b) in &exclusions[1..] {
        if a <= hi {
            hi = hi.max(b);
        } else {
            removed += hi - lo + 1;
            (lo, hi) = (a, b);
        }
    }
    window - removed - (hi - lo + 1)
}

#[cfg(test)]
mod tests {
    use super::count;
    #[test]
    fn extremes_and_empty() {
        assert_eq!(count(&[], u64::MAX, 1), u64::MAX);
        assert_eq!(count(&[u64::MAX], u64::MAX, 1), u64::MAX);
        assert_eq!(count(&[0, 1], u64::MAX, 1), 1);
        assert_eq!(count(&[0, 0], u64::MAX, 1), 0);
        assert_eq!(count(&[0, u64::MAX], u64::MAX, 1), u64::MAX);
    }
}
