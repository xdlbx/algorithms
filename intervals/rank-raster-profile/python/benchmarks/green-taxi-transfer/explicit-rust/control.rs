use rank_raster_profile::{run, Method};
type Profile = Vec<(usize, u64)>;

#[cfg(target_arch = "aarch64")]
fn neon(values: &mut [u16]) {
    use std::arch::aarch64::*;
    unsafe {
        let zero = vdupq_n_u16(0);
        let mut prev = zero;
        let (chunks, last) = values.as_chunks_mut::<8>();
        for g in chunks {
            let mut v = vld1q_u16(g.as_ptr());
            v = vaddq_u16(v, vextq_u16::<7>(zero, v));
            v = vaddq_u16(v, vextq_u16::<6>(zero, v));
            v = vaddq_u16(v, vextq_u16::<4>(zero, v));
            v = vaddq_u16(v, prev);
            vst1q_u16(g.as_mut_ptr(), v);
            prev = vdupq_laneq_u16::<7>(v);
        }
        let mut carry = vgetq_lane_u16::<0>(prev);
        for v in last {
            carry += *v;
            *v = carry;
        }
    }
}
#[cfg(not(target_arch = "aarch64"))]
fn neon(_: &mut [u16]) {
    panic!("NEON comparator requires AArch64")
}
pub fn explicit<const K: usize, const PACK: bool>(x: &[u64], w: u64) -> Profile {
    assert!(w > 0);
    if x.is_empty() {
        return vec![(0, w)];
    }
    let base = x[0];
    let s = x[x.len() - 1] - base;
    let size = s.checked_add(2).and_then(|z| z.div_ceil(w).checked_mul(w));
    let Some(size) = size.filter(|&n| {
        x.len() <= u16::MAX as usize && n <= 4_000_000 && n <= 16 * x.len() as u64 + 256
    }) else {
        return run(x, w, Method::Frequencies8);
    };
    let (size, w) = (size as usize, w as usize);
    let capacity = size.next_power_of_two();
    let mask = capacity - 1;
    let mut dst = vec![0u16; capacity];
    let k = x.len() / K;
    let streams: [&[u64]; K] = std::array::from_fn(|z| &x[z * k..z * k + k]);
    for i in 0..k {
        macro_rules! add {
            ($n:expr) => {{
                let ix = streams[$n][i].wrapping_sub(base).wrapping_add(1) as usize & mask;
                // The mask keeps even an invalid coordinate inside the allocated array.
                unsafe {
                    *dst.get_unchecked_mut(ix) += 1;
                }
            }};
        }
        add!(0);
        add!(1);
        add!(2);
        add!(3);
        if K >= 8 {
            add!(4);
            add!(5);
            add!(6);
            add!(7);
        }
        if K == 16 {
            add!(8);
            add!(9);
            add!(10);
            add!(11);
            add!(12);
            add!(13);
            add!(14);
            add!(15);
        }
    }
    for &v in &x[k * K..] {
        dst[(v.wrapping_sub(base).wrapping_add(1) as usize) & mask] += 1;
    }
    let dst = &mut dst[..size];
    if PACK {
        neon(dst)
    } else {
        let mut carry = 0;
        for v in dst.iter_mut() {
            carry += *v;
            *v = carry;
        }
    }
    // This fixed-width reduction uses the same special case as the package.
    #[inline(always)]
    fn reduce(dst: &[u16], w: usize, n: u16) -> Profile {
        let mut rows = dst.chunks_exact(w);
        let mut left = rows.next().unwrap();
        let mut best = left.to_vec();
        for right in rows {
            for ((r, &b), &a) in best.iter_mut().zip(right).zip(left) {
                *r = (*r).max(b - a);
            }
            left = right;
        }
        for (r, &a) in best.iter_mut().zip(left) {
            *r = (*r).max(n - a);
        }
        let mut hist = vec![0u64; usize::from(*best.iter().max().unwrap()) + 1];
        for k in best {
            hist[usize::from(k)] += 1;
        }
        hist.into_iter().enumerate().filter(|r| r.1 > 0).collect()
    }
    if w == 60 {
        reduce(dst, 60, x.len() as u16)
    } else {
        reduce(dst, w, x.len() as u16)
    }
}
