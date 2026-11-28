fn rotate(residue: u64, anchor: u64, w: u64) -> u64 {
    if residue >= anchor {
        residue - anchor
    } else {
        w - (anchor - residue)
    }
}

fn after(key: u64, w: u64) -> u64 {
    let r = key % w;
    if r == w - 1 {
        0
    } else {
        r + 1
    }
}

pub fn dispatch<F>(keys: &[u64], w: u64, cap: usize, solver: F) -> u64
where
    F: FnOnce(&[u64], u64, usize, u64, u64) -> u64,
{
    assert!(w != 0 && cap != 0, "positive width and capacity required");
    if keys.len() <= cap {
        return w;
    }
    if w <= 64 {
        return solver(keys, w, cap, 0, w);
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
        let a = after(x, w);
        if gap <= 64 {
            return solver(keys, w, cap, a, gap);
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

pub fn count(keys: &[u64], w: u64, c: usize) -> u64 {
    dispatch(keys, w, c, region)
}

fn region(keys: &[u64], w: u64, c: usize, anchor: u64, length: u64) -> u64 {
    let (mut left, mut right) = (0, length - 1);
    let mut delta: Option<[i64; 65]> = None;
    for (&x, &y) in keys.iter().zip(&keys[c..]) {
        let gap = y - x;
        if gap >= w {
            continue;
        }
        if gap == 0 {
            return 0;
        }
        let a = rotate(after(x, w), anchor, w);
        let b = rotate(y % w, anchor, w);
        if a <= b {
            left = left.max(a);
            right = right.min(b);
            if left > right {
                return 0;
            }
        } else if b < right && left < a {
            if b < left {
                if a > right {
                    return 0;
                }
                left = a;
            } else if a > right {
                right = b;
            } else if b + 1 < a {
                let changes = delta.get_or_insert_with(|| [0; 65]);
                changes[b as usize + 1] += 1;
                changes[a as usize] -= 1;
            }
        }
    }
    let Some(changes) = delta else {
        return right - left + 1;
    };
    let (mut live, mut cover) = (0, 0);
    for (j, &change) in changes[..=right as usize].iter().enumerate() {
        cover += change;
        if j >= left as usize && cover == 0 {
            live += 1;
        }
    }
    live
}

fn finish_exclusions(keys: &[u64], w: u64, cap: usize, left: u64, right: u64, nwrap: usize) -> u64 {
    let window = right - left + 1;
    let mut exclusions = Vec::with_capacity(nwrap);
    for (&x, &y) in keys.iter().zip(&keys[cap..]) {
        if y - x >= w {
            continue;
        }
        let (a, b) = (after(x, w), y % w);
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
