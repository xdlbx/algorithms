//! Sparse distribution of maximum bucket occupancy over every integer phase.
pub type Profile = Vec<(usize, u64)>;

#[derive(Clone, Copy, Default)]
struct Group {
    start: usize,
    end: usize,
    base: u64,
}
impl Group {
    fn len(self) -> usize {
        self.end - self.start
    }
    fn before(self, x: &[u64], r: u64) -> usize {
        self.start + x[self.start..self.end].partition_point(|v| *v - self.base < r)
    }
}
type Pair = (Group, Group);
fn group(x: &[u64], base: u64, w: u64) -> Group {
    let hi = base.saturating_add(w - 1);
    Group {
        start: x.partition_point(|v| *v < base),
        end: x.partition_point(|v| *v <= hi),
        base,
    }
}
fn seed(x: &[u64], w: u64) -> usize {
    let n = x.len();
    let mut floor = 1;
    let m = n.min(17);
    for j in 0..m {
        let i = (j as u128 * (n - 1) as u128 / (m - 1).max(1) as u128) as usize;
        let v = x[i];
        floor = floor.max(group(x, v - v % w, w).len().div_ceil(2));
        floor = floor.max(x.partition_point(|t| *t <= v) - x.partition_point(|t| *t < v));
    }
    let mut size = 4usize;
    while size < n {
        for j in 0..17 {
            let i = (j as u128 * (n - size) as u128 / 16) as usize;
            let bins = 1 + u128::from(x[i + size - 1] - x[i]).div_ceil(u128::from(w));
            floor = floor.max((size as u128).div_ceil(bins) as usize);
        }
        size = size.saturating_mul(4);
    }
    let bins = 1 + u128::from(x[n - 1] - x[0]).div_ceil(u128::from(w));
    floor.max((n as u128).div_ceil(bins) as usize)
}
fn ranked_pairs(x: &[u64], w: u64, floor: usize) -> Vec<Pair> {
    let mut pairs = Vec::new();
    let mut last = None;
    for i in (floor..x.len()).step_by(floor + 1) {
        let b = x[i] - x[i] % w;
        if last == Some(b) {
            continue;
        }
        let here = group(x, b, w);
        if last.is_none() || b.checked_sub(w) != last {
            let left = b.checked_sub(w).map(|v| group(x, v, w)).unwrap_or_default();
            if left.len() + here.len() > floor {
                pairs.push((left, here));
            }
        }
        let right = b.checked_add(w).map(|v| group(x, v, w)).unwrap_or_default();
        if right.len() + here.len() > floor {
            pairs.push((here, right));
        }
        last = Some(b);
    }
    pairs
}
fn aligned_groups(x: &[u64], w: u64) -> Vec<Group> {
    let mut groups = vec![Group::default()];
    let mut i = 0;
    let mut prev = None;
    while i < x.len() {
        let b = x[i] - x[i] % w;
        if prev.is_some() && b.checked_sub(w) != prev {
            groups.push(Group::default());
        }
        let hi = b.saturating_add(w - 1);
        let mut j = i + 1;
        while j < x.len() && x[j] <= hi {
            j += 1;
        }
        groups.push(Group {
            start: i,
            end: j,
            base: b,
        });
        prev = Some(b);
        i = j;
    }
    groups.push(Group::default());
    groups
}
fn compact(h: Vec<u64>) -> Profile {
    h.into_iter().enumerate().filter(|x| x.1 != 0).collect()
}
fn pair_kernel(xs: &[u64], w: u64, pairs: &[Pair], floor: usize, parts: u64) -> Profile {
    if pairs.is_empty() {
        return vec![(floor, w)];
    }
    let bound = pairs
        .iter()
        .map(|(a, b)| a.len() + b.len())
        .max()
        .unwrap()
        .max(floor);
    let mut hist = vec![0; bound + 1];
    let parts = parts.min(w);
    for k in 0..parts {
        let start = (u128::from(k) * u128::from(w) / u128::from(parts)) as u64;
        let stop = (u128::from(k + 1) * u128::from(w) / u128::from(parts)) as u64;
        let mut local = floor;
        let mut keep = Vec::new();
        for &(left, right) in pairs {
            let i = left.before(xs, start);
            let j = right.before(xs, start);
            let at_end = left.before(xs, stop - 1);
            let bt_end = right.before(xs, stop - 1);
            let lo = left.end - at_end + j - right.start;
            let hi = left.end - i + bt_end - right.start;
            local = local.max(lo);
            if hi > local {
                keep.push((left, right, i, j, at_end, bt_end, hi));
            }
        }
        let mut events = Vec::new();
        let mut heights = Vec::new();
        for (left, right, mut i, mut j, i_end, j_end, hi) in keep {
            if hi <= local {
                continue;
            }
            let id = heights.len();
            let mut height = left.end - i + j - right.start;
            let mut prev = height.max(local);
            heights.push(prev);
            while i < i_end || j < j_end {
                let a = if i < i_end {
                    xs[i] - left.base
                } else {
                    u64::MAX
                };
                let b = if j < j_end {
                    xs[j] - right.base
                } else {
                    u64::MAX
                };
                let r = a.min(b);
                while i < i_end && xs[i] - left.base == r {
                    i += 1;
                    height -= 1;
                }
                while j < j_end && xs[j] - right.base == r {
                    j += 1;
                    height += 1;
                }
                let upto = height.max(local);
                if upto != prev {
                    events.push((r + 1, id, upto));
                    prev = upto;
                }
            }
        }
        let mut freq = vec![0usize; bound + 1];
        let mut peak = local;
        for &h in &heights {
            freq[h] += 1;
            peak = peak.max(h);
        }
        events.sort_unstable();
        let mut prev = start;
        let mut idx = 0;
        while idx < events.len() {
            let phase = events[idx].0;
            hist[peak] += phase - prev;
            while idx < events.len() && events[idx].0 == phase {
                let (_, id, h) = events[idx];
                freq[heights[id]] -= 1;
                freq[h] += 1;
                heights[id] = h;
                peak = peak.max(h);
                idx += 1;
            }
            while peak > local && freq[peak] == 0 {
                peak -= 1;
            }
            prev = phase;
        }
        hist[peak] += stop - prev;
    }
    compact(hist)
}
/// Return sorted (maximum occupancy, number of phases) pairs. Input must be sorted
/// nondecreasingly and width positive. Duplicate ticks are distinct events.
pub fn profile(xs: &[u64], w: u64) -> Profile {
    assert!(w > 0);
    if xs.is_empty() {
        return vec![(0, w)];
    }
    let floor = seed(xs, w);
    let pairs = ranked_pairs(xs, w, floor);
    pair_kernel(
        xs,
        w,
        &pairs,
        floor,
        if pairs.len() > 3 && w >= 64 { 8 } else { 1 },
    )
}
/// Study controls use the same per-pair exact sweep with alternate search plans.
#[doc(hidden)]
pub fn rank_unsectored(xs: &[u64], w: u64) -> Profile {
    assert!(w > 0);
    if xs.is_empty() {
        return vec![(0, w)];
    }
    let floor = seed(xs, w);
    pair_kernel(xs, w, &ranked_pairs(xs, w, floor), floor, 1)
}
#[doc(hidden)]
pub fn aligned(xs: &[u64], w: u64, prune: bool) -> Profile {
    assert!(w > 0);
    let groups = aligned_groups(xs, w);
    let floor = if prune {
        groups.iter().map(|g| g.len()).max().unwrap().div_ceil(2)
    } else {
        0
    };
    let pairs: Vec<_> = groups
        .windows(2)
        .filter(|p| p[0].len() + p[1].len() > floor)
        .map(|p| (p[0], p[1]))
        .collect();
    pair_kernel(xs, w, &pairs, floor, 1)
}

#[doc(hidden)]
pub fn windows(xs: &[u64], w: u64) -> Profile {
    if xs.is_empty() {
        return vec![(0, w)];
    }
    let floor = seed(xs, w);
    let mut pairs = Vec::new();
    let mut prev = None;
    for i in 0..xs.len() - floor {
        if xs[i + floor] - xs[i] >= w {
            continue;
        }
        let base = xs[i] - xs[i] % w;
        if prev == Some(base) {
            continue;
        }
        let current = group(xs, base, w);
        if prev.is_none() || base.checked_sub(w) != prev {
            let a = base
                .checked_sub(w)
                .map_or(Group::default(), |v| group(xs, v, w));
            if a.len() + current.len() > floor {
                pairs.push((a, current));
            }
        }
        let b = base
            .checked_add(w)
            .map_or(Group::default(), |v| group(xs, v, w));
        if b.len() + current.len() > floor {
            pairs.push((current, b));
        }
        prev = Some(base);
    }
    pair_kernel(xs, w, &pairs, floor, 1)
}
#[doc(hidden)]
pub fn dense_hist(xs: &[u64], w: u64, point: fn(&[u64], u64) -> Profile) -> Profile {
    if xs.is_empty() {
        return vec![(0, w)];
    }
    if w > 4096 {
        return point(xs, w);
    }
    let groups = aligned_groups(xs, w);
    let width = w as usize;
    if groups.len() > 4_000_000 / width {
        return point(xs, w);
    }
    let mut previous = vec![0usize; width];
    let mut current = vec![0usize; width];
    let mut peaks = vec![0usize; width];
    let mut size = 0;
    for g in groups {
        current.fill(0);
        for &x in &xs[g.start..g.end] {
            let p = (x - g.base + 1) as usize;
            if p < width {
                current[p] += 1;
            }
        }
        let mut prefix = 0;
        for i in 0..width {
            prefix += current[i];
            current[i] = prefix;
            peaks[i] = peaks[i].max(size - previous[i] + prefix);
        }
        size = g.len();
        std::mem::swap(&mut previous, &mut current);
    }
    let mut h = vec![0u64; peaks.iter().copied().max().unwrap() + 1];
    for p in peaks {
        h[p] += 1;
    }
    compact(h)
}
