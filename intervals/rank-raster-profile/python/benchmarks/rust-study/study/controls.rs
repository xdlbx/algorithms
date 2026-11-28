use peak_pair_profile::Profile;

fn sparse(h: Vec<u64>) -> Profile {
    h.into_iter().enumerate().filter(|v| v.1 > 0).collect()
}
/// Conventional point-crossing sweep with frequencies of current bin levels.
pub fn points(xs: &[u64], w: u64) -> Profile {
    if xs.is_empty() {
        return vec![(0, w)];
    }
    let mut levels = vec![0usize];
    let mut events = Vec::with_capacity(xs.len());
    let mut old = None;
    let mut id = 0;
    for &x in xs {
        let b = x - x % w;
        if old != Some(b) {
            if let Some(prev) = old {
                if b - prev != w {
                    levels.push(0);
                }
            }
            id = levels.len();
            levels.push(0);
            old = Some(b);
        }
        levels[id] += 1;
        let r = x - b;
        if r < w - 1 {
            events.push((r + 1, id));
        }
    }
    let mut freq = vec![0usize; xs.len() + 1];
    let mut top = 0;
    for &l in &levels {
        freq[l] += 1;
        top = top.max(l);
    }
    events.sort_unstable();
    let mut hist = vec![0u64; xs.len() + 1];
    let mut old_phase = 0;
    let mut i = 0;
    while i < events.len() {
        let phase = events[i].0;
        hist[top] += phase - old_phase;
        while i < events.len() && events[i].0 == phase {
            let b = events[i].1;
            freq[levels[b]] -= 1;
            levels[b] -= 1;
            freq[levels[b]] += 1;
            freq[levels[b - 1]] -= 1;
            levels[b - 1] += 1;
            freq[levels[b - 1]] += 1;
            top = top.max(levels[b - 1]);
            i += 1;
        }
        while freq[top] == 0 {
            top -= 1;
        }
        old_phase = phase;
    }
    hist[top] += w - old_phase;
    sparse(hist)
}
fn find(parents: &mut [usize], mut i: usize) -> usize {
    while parents[i] != i {
        parents[i] = parents[parents[i]];
        i = parents[i];
    }
    i
}
/// Independent two-cursor chronological sliding occupancy, folded into residues.
pub fn envelope(xs: &[u64], w: u64) -> Profile {
    if xs.is_empty() {
        return vec![(0, w)];
    }
    let (mut left, mut maxh) = (0, 0);
    for i in 0..xs.len() {
        while xs[i] - xs[left] >= w {
            left += 1;
        }
        maxh = maxh.max(i - left + 1);
    }
    let floor = maxh.div_ceil(2);
    if floor == maxh {
        return vec![(maxh, w)];
    }
    let mut runs = Vec::new();
    let (mut a, mut b, mut h) = (0, 0, 0usize);
    let (mut prev, mut key) = (0u128, 0u64);
    while a < xs.len() || b < xs.len() {
        let open = xs.get(a).map_or(u128::MAX, |&v| u128::from(v));
        let close = xs
            .get(b)
            .map_or(u128::MAX, |&v| u128::from(v) + u128::from(w));
        let t = open.min(close);
        if h > floor {
            let len = (t - prev) as u64;
            let r = key % w;
            if len <= w - r {
                if len > 0 {
                    runs.push((h, r, r + len));
                }
            } else {
                runs.push((h, r, w));
                runs.push((h, 0, len - (w - r)));
            }
        }
        key = if open == t { xs[a] } else { xs[b] };
        if open == t {
            let v = xs[a];
            while a < xs.len() && xs[a] == v {
                a += 1;
                h += 1;
            }
        }
        if close == t {
            let v = xs[b];
            while b < xs.len() && xs[b] == v {
                b += 1;
                h -= 1;
            }
        }
        prev = t;
    }
    if runs.is_empty() {
        return vec![(floor, w)];
    }
    runs.sort_unstable_by_key(|s| std::cmp::Reverse(s.0));
    let dense = w <= 65536 && w as usize <= 2 * runs.len() + 1024;
    let mut axis = Vec::new();
    if !dense {
        axis.extend([0, w]);
        for &(_, a, b) in &runs {
            axis.extend([a, b]);
        }
        axis.sort_unstable();
        axis.dedup();
    }
    let size = if dense { w as usize } else { axis.len() - 1 };
    let mut parent: Vec<usize> = (0..=size).collect();
    let mut hist = vec![0; maxh + 1];
    hist[floor] = w;
    for (h, a, b) in runs {
        let start = if dense {
            a as usize
        } else {
            axis.binary_search(&a).unwrap()
        };
        let stop = if dense {
            b as usize
        } else {
            axis.binary_search(&b).unwrap()
        };
        let mut i = find(&mut parent, start);
        while i < stop {
            let d = if dense { 1 } else { axis[i + 1] - axis[i] };
            hist[h] += d;
            hist[floor] -= d;
            parent[i] = find(&mut parent, i + 1);
            i = parent[i];
        }
    }
    sparse(hist)
}
pub fn direct(xs: &[u64], w: u64) -> Profile {
    let mut h = vec![0; xs.len() + 1];
    for p in 0..w {
        let mut prev = None;
        let mut run = 0;
        let mut top = 0;
        for &x in xs {
            let b = if x < p { None } else { Some((x - p) / w) };
            if prev == Some(b) {
                run += 1;
            } else {
                run = 1;
                prev = Some(b);
            }
            top = top.max(run);
        }
        h[top] += 1;
    }
    sparse(h)
}

fn isolated_compact(xs: &[u64], w: u64) -> Profile {
    let n = xs.len();
    let mut h = vec![0; n + 1];
    h[n] = w - (xs[n - 1] - xs[0]);
    for j in 1..n {
        h[j.max(n - j)] += xs[j] - xs[j - 1];
    }
    sparse(h)
}
pub fn isolated(xs: &[u64], w: u64) -> Profile {
    let n = xs.len();
    if n <= 1 || xs[0] == xs[n - 1] {
        return vec![(n, w)];
    }
    if xs[n - 1] - xs[0] < w {
        return isolated_compact(xs, w);
    }
    let (mut best, mut second, mut first, mut last, mut i) = (0, 0, 0, 0, 0);
    while i < n {
        let mut j = i + 1;
        while j < n && xs[j] - xs[j - 1] < w {
            j += 1;
        }
        if j - i > best {
            second = best;
            best = j - i;
            first = i;
            last = j;
        } else {
            second = second.max(j - i);
        }
        i = j;
    }
    if best == 1 {
        return vec![(1, w)];
    }
    if second <= best.div_ceil(2) && xs[last - 1] - xs[first] < w {
        return isolated_compact(&xs[first..last], w);
    }
    points(xs, w)
}
