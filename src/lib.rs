//! Full sparse occupancy histogram from a sorted event stream.
#[path = "fallback.rs"]
mod peak_pair_profile;
use peak_pair_profile::Profile;

#[derive(Clone, Copy)]
pub enum Method {
    Scatter,
    ScatterBranch,
    Skip,
    Special,
    SpecialSkip,
    FV1,
    FV4,
    FV16,
    FVB,
    FS8,
    FS4,

    Narrow,
    Narrow8,
    NarrowFreq8,
    NarrowFreq16,
    Narrow16,
    NarrowBanks,
    NarrowVec,
    NarrowVecFreq8,

    Lanes4,
    Lanes8,
    Frequencies4,
    Frequencies8,
    Bank4,
    Bank8,
    RunEnds,
    Frequencies,
    SortedFill,
    TileScatter,
    Sliding,
}

struct Layout {
    width: usize,
    size: usize,
    base: u64,
}
fn layout(xs: &[u64], w: u64) -> Option<Layout> {
    let span = xs.last()?.checked_sub(xs[0])?;
    let shape = span.checked_add(2)?.div_ceil(w).checked_mul(w)?;
    if xs.len() >= u32::MAX as usize || shape > 4_000_000 || shape > 16 * (xs.len() as u64) + 256 {
        return None;
    }
    Some(Layout {
        width: w as usize,
        size: shape as usize,
        base: xs[0],
    })
}
fn compact(heights: &[u32]) -> Profile {
    let maximum = heights.iter().copied().max().unwrap_or(0) as usize;
    let mut freq = vec![0u64; maximum + 1];
    for &h in heights {
        freq[h as usize] += 1;
    }
    freq.into_iter().enumerate().filter(|r| r.1 != 0).collect()
}
#[inline]
fn fold_rows(out: &mut [u32], left: &[u32], right: &[u32]) {
    for ((m, &a), &b) in out.iter_mut().zip(left).zip(right) {
        *m = (*m).max(b - a);
    }
}
fn fold(xs: &[u64], cfg: &Layout, cdf: &[u32]) -> Profile {
    let w = cfg.width;
    let mut rows = cdf.chunks_exact(w);
    let mut last = rows.next().unwrap();
    let mut best = last.to_owned();
    for r in rows {
        fold_rows(&mut best, last, r);
        last = r;
    }
    let n = xs.len() as u32;
    for (m, &a) in best.iter_mut().zip(last) {
        *m = (*m).max(n - a);
    }
    compact(&best)
}
fn tile(xs: &[u64], cfg: &Layout) -> Profile {
    let w = cfg.width;
    let mut old = vec![0; w];
    let mut cur = vec![0; w];
    let mut best = vec![0; w];
    let mut i = 0;
    let mut carry = 0;
    for start in (0..cfg.size).step_by(w) {
        cur.fill(0);
        let stop = start + w;
        let n = xs[i..].partition_point(|v| *v - cfg.base < (stop - 1) as u64);
        for &x in &xs[i..i + n] {
            i += 1;
            cur[((x - cfg.base) as usize + 1) - start] = i as u32;
        }
        for v in &mut cur {
            carry = carry.max(*v);
            *v = carry;
        }
        fold_rows(&mut best, &old, &cur);
        std::mem::swap(&mut cur, &mut old);
    }
    for (h, &prev) in best.iter_mut().zip(&old) {
        *h = (*h).max(xs.len() as u32 - prev);
    }
    compact(&best)
}
fn slide(xs: &[u64], cfg: &Layout) -> Profile {
    let w = cfg.width;
    let mut freq = vec![0u32; cfg.size];
    for &x in xs {
        freq[(x - cfg.base) as usize] += 1;
    }
    let mut peaks = vec![0; w];
    let mut h = 0;
    for (p, &add) in peaks.iter_mut().zip(&freq[..w]) {
        h += add;
        *p = h;
    }
    for i in (w..cfg.size).step_by(w) {
        for ((p, &a), &b) in peaks.iter_mut().zip(&freq[i - w..i]).zip(&freq[i..i + w]) {
            h = h - a + b;
            *p = (*p).max(h);
        }
    }
    for (p, &a) in peaks.iter_mut().zip(&freq[cfg.size - w..]) {
        h -= a;
        *p = (*p).max(h);
    }
    compact(&peaks)
}
// Split the sorted input into contiguous independent streams. Shared
// timestamps at partition boundaries need one rank repair after overwrite.
fn lanes<const N: usize, const FREQ: bool>(xs: &[u64], base: u64, dest: &mut [u32]) {
    let stride = xs.len() / N;
    for i in 0..stride {
        for k in 0..N {
            let at = i + k * stride;
            let slot = (xs[at] - base) as usize + 1;
            if FREQ {
                dest[slot] += 1
            } else {
                dest[slot] = (at + 1) as u32
            }
        }
    }
    for (i, &x) in xs[N * stride..].iter().enumerate() {
        let target = &mut dest[(x - base) as usize + 1];
        if FREQ {
            *target += 1
        } else {
            *target = (N * stride + i + 1) as u32
        }
    }
    if !FREQ && stride > 0 {
        for k in 1..N {
            let x = xs[k * stride];
            if x == xs[k * stride - 1] {
                dest[(x - base) as usize + 1] = xs.partition_point(|v| *v <= x) as u32;
            }
        }
    }
}
// Conventional independent replicated counters, merged before cumulative sum.
fn bank<const N: usize>(xs: &[u64], base: u64, dest: &mut [u32]) {
    let size = dest.len();
    let mut extra = vec![0u32; size * N];
    let (body, tail) = xs.as_chunks::<N>();
    for group in body {
        for (i, &v) in group.iter().enumerate() {
            extra[i * size + (v - base) as usize + 1] += 1;
        }
    }
    for &v in tail {
        dest[(v - base) as usize + 1] += 1;
    }
    for b in extra.chunks_exact(size) {
        for (d, &v) in dest.iter_mut().zip(b) {
            *d += v;
        }
    }
}

#[cfg(target_arch = "aarch64")]
fn prefix16<const FREQ: bool, const SKIP: bool>(values: &mut [u16]) {
    use std::arch::aarch64::*;
    // All accesses are to exact 8-element chunks. vext shifts in zero lanes.
    unsafe {
        let zero = vdupq_n_u16(0);
        let mut prev = zero;
        let (chunks, rest) = values.as_chunks_mut::<8>();
        for chunk in chunks {
            let mut x = vld1q_u16(chunk.as_ptr());
            if SKIP && vminvq_u16(x) != 0 {
                prev = vdupq_laneq_u16::<7>(x);
                continue;
            }
            // Monotone positive ranks make inclusive max the last observed rank.
            macro_rules! join {
                ($a:expr,$b:expr) => {
                    if FREQ {
                        vaddq_u16($a, $b)
                    } else {
                        vmaxq_u16($a, $b)
                    }
                };
            }
            x = join!(x, vextq_u16::<7>(zero, x));
            x = join!(x, vextq_u16::<6>(zero, x));
            x = join!(x, vextq_u16::<4>(zero, x));
            x = join!(x, prev);
            vst1q_u16(chunk.as_mut_ptr(), x);
            prev = vdupq_laneq_u16::<7>(x);
        }
        let mut carry = vgetq_lane_u16::<0>(prev);
        for v in rest {
            carry = if FREQ { carry + *v } else { carry.max(*v) };
            *v = carry
        }
    }
}
#[cfg(not(target_arch = "aarch64"))]
fn prefix16<const FREQ: bool, const SKIP: bool>(values: &mut [u16]) {
    let mut val = 0;
    for r in values {
        val = if FREQ { val + *r } else { val.max(*r) };
        *r = val;
    }
}
fn narrow<
    const N: usize,
    const FREQ: bool,
    const VECTOR: bool,
    const BANK: bool,
    const SKIP: bool,
    const FIX: bool,
>(
    xs: &[u64],
    cfg: &Layout,
) -> Profile {
    let size = cfg.size.next_power_of_two();
    let mask = size - 1;
    let mut cdf = vec![0u16; size];
    let base = cfg.base;
    let stride = xs.len() / N;
    // The mask bounds all native accesses even when the caller supplies an
    // unsorted list. On valid inputs the full original offset fits the mask.
    if BANK {
        let mut b = vec![0u16; 4 * size];
        let (body, rem) = xs.as_chunks::<4>();
        for g in body {
            for (j, &x) in g.iter().enumerate() {
                let slot = (x.wrapping_sub(base).wrapping_add(1) as usize) & mask;
                unsafe {
                    *b.get_unchecked_mut(j * size + slot) += 1;
                }
            }
        }
        for &x in rem {
            cdf[(x.wrapping_sub(base).wrapping_add(1) as usize) & mask] += 1;
        }
        for row in b.chunks_exact(size) {
            for (d, &a) in cdf.iter_mut().zip(row) {
                *d += a;
            }
        }
    } else {
        for i in 0..stride {
            for k in 0..N {
                let index = i + k * stride;
                let slot = (xs[index].wrapping_sub(base).wrapping_add(1) as usize) & mask;
                let v = unsafe { cdf.get_unchecked_mut(slot) };
                if FREQ {
                    *v += 1
                } else {
                    *v = (index + 1) as u16
                }
            }
        }
        for (j, &x) in xs[N * stride..].iter().enumerate() {
            let v = &mut cdf[(x.wrapping_sub(base).wrapping_add(1) as usize) & mask];
            if FREQ {
                *v += 1
            } else {
                *v = (N * stride + j + 1) as u16;
            }
        }
        if !FREQ && stride > 0 {
            for k in 1..N {
                let x = xs[k * stride];
                if x == xs[k * stride - 1] {
                    cdf[(x.wrapping_sub(base).wrapping_add(1) as usize) & mask] =
                        xs.partition_point(|v| *v <= x) as u16;
                }
            }
        }
    }
    let cdf = &mut cdf[..cfg.size];
    if VECTOR {
        prefix16::<FREQ, SKIP>(cdf)
    } else {
        let mut carry = 0;
        for v in cdf.iter_mut() {
            carry = if FREQ { carry + *v } else { carry.max(*v) };
            *v = carry;
        }
    }
    if FIX {
        match cfg.width {
            60 => return narrow_fold(cdf, xs.len(), 60),
            300 => return narrow_fold(cdf, xs.len(), 300),
            900 => return narrow_fold(cdf, xs.len(), 900),
            3600 => return narrow_fold(cdf, xs.len(), 3600),
            _ => {}
        }
    }
    narrow_fold(cdf, xs.len(), cfg.width)
}
#[inline(always)]
fn narrow_fold(cdf: &[u16], n: usize, w: usize) -> Profile {
    let mut rows = cdf.chunks_exact(w);
    let mut last = rows.next().unwrap();
    let mut peaks = last.to_vec();
    for row in rows {
        for ((m, &a), &b) in peaks.iter_mut().zip(last).zip(row) {
            *m = (*m).max(b - a);
        }
        last = row;
    }
    for (m, &a) in peaks.iter_mut().zip(last) {
        *m = (*m).max(n as u16 - a);
    }
    let mx = peaks.iter().copied().max().unwrap_or(0);
    let mut counts = vec![0u64; usize::from(mx) + 1];
    for x in peaks {
        counts[usize::from(x)] += 1;
    }
    counts
        .into_iter()
        .enumerate()
        .filter(|r| r.1 != 0)
        .collect()
}

/// Exact variants for comparing rank overwrite with the conventional cumulative frequency array.
pub fn run(xs: &[u64], w: u64, mode: Method) -> Profile {
    assert!(w > 0, "positive width required");
    if xs.is_empty() {
        return vec![(0, w)];
    }
    let Some(cfg) = layout(xs, w) else {
        return peak_pair_profile::profile(xs, w);
    };
    match mode {
        Method::Skip => {
            if xs.len() <= u16::MAX as usize {
                return narrow::<1, false, true, false, true, false>(xs, &cfg);
            } else {
                return run(xs, w, Method::Scatter);
            }
        }
        Method::Special => {
            if xs.len() <= u16::MAX as usize {
                return narrow::<1, false, true, false, false, true>(xs, &cfg);
            } else {
                return run(xs, w, Method::Scatter);
            }
        }
        Method::SpecialSkip => {
            if xs.len() <= u16::MAX as usize {
                return narrow::<1, false, true, false, true, true>(xs, &cfg);
            } else {
                return run(xs, w, Method::Scatter);
            }
        }
        Method::FV1 => {
            if xs.len() <= u16::MAX as usize {
                return narrow::<1, true, true, false, false, false>(xs, &cfg);
            } else {
                return run(xs, w, Method::Frequencies8);
            }
        }
        Method::FV4 => {
            if xs.len() <= u16::MAX as usize {
                return narrow::<4, true, true, false, false, false>(xs, &cfg);
            } else {
                return run(xs, w, Method::Frequencies8);
            }
        }
        Method::FV16 => {
            if xs.len() <= u16::MAX as usize {
                return narrow::<16, true, true, false, false, false>(xs, &cfg);
            } else {
                return run(xs, w, Method::Frequencies8);
            }
        }
        Method::FVB => {
            if xs.len() <= u16::MAX as usize {
                return narrow::<4, true, true, true, false, false>(xs, &cfg);
            } else {
                return run(xs, w, Method::Frequencies8);
            }
        }
        Method::FS8 => {
            if xs.len() <= u16::MAX as usize {
                return narrow::<8, true, true, false, false, true>(xs, &cfg);
            } else {
                return run(xs, w, Method::Frequencies8);
            }
        }
        Method::FS4 => {
            if xs.len() <= u16::MAX as usize {
                return narrow::<4, true, true, false, false, true>(xs, &cfg);
            } else {
                return run(xs, w, Method::Frequencies8);
            }
        }
        Method::Narrow => {
            if xs.len() <= u16::MAX as usize {
                return narrow::<1, false, false, false, false, false>(xs, &cfg);
            } else {
                return run(xs, w, Method::Scatter);
            }
        }
        Method::Narrow8 => {
            if xs.len() <= u16::MAX as usize {
                return narrow::<8, false, false, false, false, false>(xs, &cfg);
            } else {
                return run(xs, w, Method::Scatter);
            }
        }
        Method::Narrow16 => {
            if xs.len() <= u16::MAX as usize {
                return narrow::<16, false, false, false, false, false>(xs, &cfg);
            } else {
                return run(xs, w, Method::Scatter);
            }
        }
        Method::NarrowVec => {
            if xs.len() <= u16::MAX as usize {
                return narrow::<1, false, true, false, false, false>(xs, &cfg);
            } else {
                return run(xs, w, Method::Scatter);
            }
        }
        Method::NarrowFreq8 => {
            if xs.len() <= u16::MAX as usize {
                return narrow::<8, true, false, false, false, false>(xs, &cfg);
            } else {
                return run(xs, w, Method::Frequencies8);
            }
        }
        Method::NarrowFreq16 => {
            if xs.len() <= u16::MAX as usize {
                return narrow::<16, true, false, false, false, false>(xs, &cfg);
            } else {
                return run(xs, w, Method::Frequencies8);
            }
        }
        Method::NarrowVecFreq8 => {
            if xs.len() <= u16::MAX as usize {
                return narrow::<8, true, true, false, false, false>(xs, &cfg);
            } else {
                return run(xs, w, Method::Frequencies8);
            }
        }
        Method::NarrowBanks => {
            if xs.len() <= u16::MAX as usize {
                return narrow::<4, true, false, true, false, false>(xs, &cfg);
            } else {
                return run(xs, w, Method::Frequencies8);
            }
        }
        _ => {}
    }
    if matches!(mode, Method::TileScatter) {
        return tile(xs, &cfg);
    }
    if matches!(mode, Method::Sliding) {
        return slide(xs, &cfg);
    }
    let mut cdf = vec![0u32; cfg.size];
    let mut current = 0;
    match mode {
        Method::Scatter
        | Method::ScatterBranch
        | Method::RunEnds
        | Method::Lanes4
        | Method::Lanes8 => {
            match mode {
                Method::Lanes4 => lanes::<4, false>(xs, cfg.base, &mut cdf),
                Method::Lanes8 => lanes::<8, false>(xs, cfg.base, &mut cdf),
                Method::RunEnds => {
                    for (i, win) in xs.windows(2).enumerate() {
                        if win[0] != win[1] {
                            cdf[(win[0] - cfg.base) as usize + 1] = (i + 1) as u32
                        }
                    }
                    cdf[(xs[xs.len() - 1] - cfg.base) as usize + 1] = xs.len() as u32;
                }
                _ => {
                    for (i, &x) in xs.iter().enumerate() {
                        cdf[(x - cfg.base) as usize + 1] = (i + 1) as u32;
                    }
                }
            }
            if !matches!(mode, Method::ScatterBranch) {
                for v in &mut cdf {
                    current = current.max(*v);
                    *v = current;
                }
            } else {
                for v in &mut cdf {
                    if *v == 0 {
                        *v = current
                    } else {
                        current = *v;
                    }
                }
            }
        }
        Method::Frequencies
        | Method::Frequencies4
        | Method::Frequencies8
        | Method::Bank4
        | Method::Bank8 => {
            match mode {
                Method::Frequencies4 => lanes::<4, true>(xs, cfg.base, &mut cdf),
                Method::Frequencies8 => lanes::<8, true>(xs, cfg.base, &mut cdf),
                Method::Bank4 => bank::<4>(xs, cfg.base, &mut cdf),
                Method::Bank8 => bank::<8>(xs, cfg.base, &mut cdf),
                _ => {
                    for &x in xs {
                        cdf[(x - cfg.base) as usize + 1] += 1;
                    }
                }
            }
            for v in &mut cdf {
                current += *v;
                *v = current;
            }
        }
        Method::SortedFill => {
            let mut i = 0;
            for (t, r) in cdf.iter_mut().enumerate() {
                while i < xs.len() && xs[i] - cfg.base < t as u64 {
                    i += 1;
                }
                *r = i as u32;
            }
        }
        _ => unreachable!(),
    }
    fold(xs, &cfg, &cdf)
}
/// Return the exact sparse histogram for positive width and sorted unsigned keys.
/// Use packed rank rasterization for dense spans and the marked-pair method for sparse spans.
pub fn profile(xs: &[u64], w: u64) -> Profile {
    run(xs, w, Method::SpecialSkip)
}
