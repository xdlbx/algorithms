//! Count admissible integer phases for sorted unsigned 64-bit keys.
#[inline]
fn next_residue(x: u64, w: u64) -> u64 {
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
    if w <= 64 {
        return word(keys, w, cap, 0, w);
    }
    let (mut left, mut right) = (0, w - 1);
    let mut nwrap = 0;
    for (&x, &y) in keys.iter().zip(&keys[cap..]) {
        let gap = y - x;
        if gap >= w {
            continue;
        }
        if gap == 0 {
            return 0;
        }
        let a = next_residue(x, w);
        if gap <= 64 {
            return word(keys, w, cap, a, gap);
        }
        let b = y % w;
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
    if nwrap == 0 {
        return right - left + 1;
    }
    finish_exclusions(keys, w, cap, left, right, nwrap)
}

fn word(keys: &[u64], w: u64, cap: usize, anchor: u64, d: u64) -> u64 {
    let mut bits = prefix(d);
    for (&x, &y) in keys.iter().zip(&keys[cap..]) {
        let gap = y - x;
        if gap >= w {
            continue;
        }
        if gap == 0 {
            return 0;
        }
        let a = rotate(next_residue(x, w), anchor, w);
        let b = rotate(y % w, anchor, w);
        let below = prefix(a.min(d));
        let through = prefix((b + 1).min(d));
        bits &= if a <= b {
            through & !below
        } else {
            through | !below
        };
        if bits == 0 {
            return 0;
        }
    }
    u64::from(bits.count_ones())
}

fn rotate(residue: u64, anchor: u64, w: u64) -> u64 {
    if residue >= anchor {
        residue - anchor
    } else {
        w - (anchor - residue)
    }
}

fn prefix(n: u64) -> u64 {
    if n == 64 {
        u64::MAX
    } else {
        (1u64 << n) - 1
    }
}

fn finish_exclusions(keys: &[u64], w: u64, cap: usize, left: u64, right: u64, nwrap: usize) -> u64 {
    let window = right - left + 1;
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
    use std::collections::BTreeSet;

    fn occupancy(keys: &[u64], w: u64, c: usize) -> u64 {
        let mut events = BTreeSet::from([0, w]);
        for &x in keys {
            events.insert(x % w + 1);
        }
        let mut total = 0;
        let mut phase = 0;
        for stop in events {
            let mut prev = None;
            let mut size = 0;
            let valid = keys.iter().all(|&x| {
                let bin = (i128::from(x) - i128::from(phase)).div_euclid(i128::from(w));
                size = if Some(bin) == prev { size + 1 } else { 1 };
                prev = Some(bin);
                size <= c
            });
            if valid {
                total += stop - phase;
            }
            phase = stop;
        }
        total
    }
    fn check(keys: &[u64], w: u64, c: usize) {
        assert_eq!(
            count(keys, w, c),
            occupancy(keys, w, c),
            "{keys:?} w={w} c={c}"
        );
    }
    #[test]
    fn differential() {
        let top = u64::MAX;
        for mask in 0..256u64 {
            let mut keys: Vec<_> = (0..4).map(|i| (mask >> (2 * i)) & 3).collect();
            keys.sort_unstable();
            for w in 1..=10 {
                for c in 1..=4 {
                    check(&keys, w, c);
                }
            }
        }
        for w in [
            1,
            2,
            63,
            64,
            65,
            66,
            127,
            257,
            (1 << 63) - 1,
            1 << 63,
            top - 1,
            top,
        ] {
            for i in 0..180u64 {
                let base = [0, (1 << 63) - 500, top - 2048][(i % 3) as usize];
                let mut keys: Vec<_> = (0..(i % 13))
                    .map(|j| base + (j * j * 73 + i * j * 31 + i) % 1500)
                    .collect();
                keys.sort_unstable();
                check(&keys, w, (1 + i % 5) as usize);
            }
            for gap in [0, 1, 63, 64, 65] {
                for c in [1, 2] {
                    check(&[top - gap, top], w, c);
                    check(&[81, 150, 150 + gap, 345, 540], w, c);
                    check(&[0, 0, gap, 1 << 63, top], w, c);
                }
            }
        }
    }
    #[test]
    #[should_panic]
    fn reject_zero_width() {
        count(&[], 0, 1);
    }
    #[test]
    #[should_panic]
    fn reject_zero_capacity() {
        count(&[], 1, 0);
    }
}
