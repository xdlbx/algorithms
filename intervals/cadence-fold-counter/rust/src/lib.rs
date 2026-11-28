/// Count integer grid phases with no bin storing more than `capacity` keys.
/// Keys must be sorted. The capacity and width must be positive.
pub fn count(keys: &[u64], width: u64, capacity: usize) -> u64 {
    fold::<true>(keys, width, capacity)
}

/// Monotone-run alternative used in the same-input comparison.
pub fn count_runs(keys: &[u64], width: u64, capacity: usize) -> u64 {
    fold::<false>(keys, width, capacity)
}

fn fold<const PEAK: bool>(keys: &[u64], width: u64, capacity: usize) -> u64 {
    assert!(width > 0 && capacity > 0);
    if keys.len() <= capacity {
        return width;
    }
    let limit = keys.len() - capacity;
    let mut exclusions = Exclusions::new(width);
    for lane in 0..capacity.min(limit) {
        let mut top = keys[lane];
        let (mut lag, mut deepest) = (0, 0);
        for i in (lane..limit).step_by(capacity) {
            let next = keys[i + capacity];
            let gap = next - keys[i];
            if gap <= width {
                if gap <= lag {
                    return 0;
                }
                // The guard above implies lag + (width-gap) < width.
                lag += width - gap;
                deepest = deepest.max(lag);
            } else if PEAK && gap - width <= lag {
                lag -= gap - width;
            } else {
                if deepest != 0 && !exclusions.add(top, deepest) {
                    return 0;
                }
                top = next;
                lag = 0;
                deepest = 0;
            }
        }
        if deepest != 0 && !exclusions.add(top, deepest) {
            return 0;
        }
    }
    exclusions.finish()
}

struct Exclusions {
    width: u64,
    left: u64,
    right: u64,
    first: Option<(u64, u64)>,
    active: bool,
    empty: bool,
    interior: Vec<(u64, u64)>,
}

impl Exclusions {
    fn new(width: u64) -> Self {
        Self {
            width,
            left: 0,
            right: width - 1,
            first: None,
            active: false,
            empty: false,
            interior: Vec::new(),
        }
    }

    fn cut(&mut self, a: u64, b: u64) {
        if self.empty || b < self.left || self.right < a {
            return;
        }
        if a <= self.left {
            if b >= self.right {
                self.empty = true;
            } else {
                self.left = b + 1;
            }
        } else if b >= self.right {
            self.right = a - 1;
        } else {
            self.interior.push((a, b));
        }
    }

    fn arc(&mut self, key: u64, size: u64) {
        let end = key % self.width;
        let stop = end + 1;
        if size <= stop {
            self.cut(stop - size, end);
        } else {
            self.cut(0, end);
            self.cut(self.width - (size - stop), self.width - 1);
        }
    }

    fn add(&mut self, key: u64, size: u64) -> bool {
        if !self.active {
            if let Some((x, n)) = self.first {
                self.active = true;
                self.arc(x, n);
            } else {
                self.first = Some((key, size));
                return true;
            }
        }
        self.arc(key, size);
        !self.empty
    }

    fn finish(mut self) -> u64 {
        if !self.active {
            return self.width - self.first.map_or(0, |p| p.1);
        }
        if self.empty {
            return 0;
        }
        self.interior.sort_unstable();
        let mut next = self.left;
        let mut total = 0;
        for (a, b) in self.interior {
            if b < next {
                continue;
            }
            if a > self.right {
                break;
            }
            if a > next {
                total += a - next;
            }
            if b >= self.right {
                return total;
            }
            next = b + 1;
        }
        total + (self.right - next + 1)
    }
}

/// Visit each original c-step separately, then union the resulting arcs.
pub fn unfolded(keys: &[u64], w: u64, c: usize) -> u64 {
    assert!(w > 0 && c > 0);
    let mut excluded = Exclusions::new(w);
    for (&a, &b) in keys.iter().zip(keys.iter().skip(c)) {
        let gap = b - a;
        if gap == 0 {
            return 0;
        }
        if gap < w && !excluded.add(a, w - gap) {
            return 0;
        }
    }
    excluded.finish()
}

fn low(k: u64) -> u64 {
    if k == 64 {
        u64::MAX
    } else {
        (1u64 << k) - 1
    }
}

/// Single-word interval union when w ≤ 64, otherwise use the unfolded method.
pub fn word(keys: &[u64], w: u64, c: usize) -> u64 {
    assert!(w > 0 && c > 0);
    if w > 64 {
        return unfolded(keys, w, c);
    }
    let mut mask = low(w);
    for (&a, &b) in keys.iter().zip(keys.iter().skip(c)) {
        let gap = b - a;
        if gap >= w {
            continue;
        }
        if gap == 0 {
            return 0;
        }
        let stop = a % w + 1;
        let size = w - gap;
        let remove = if size <= stop {
            low(size) << (stop - size)
        } else {
            low(stop) | (low(size - stop) << (w - (size - stop)))
        };
        mask &= !remove;
        if mask == 0 {
            return 0;
        }
    }
    mask.count_ones().into()
}
