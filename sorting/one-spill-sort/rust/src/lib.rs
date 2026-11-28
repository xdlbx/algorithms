//! Ascending unsigned 64-bit integer sorting. The input stays intact until a
//! successful scatter commits or the standard-library fallback starts.
pub fn sort(values: &mut [u64]) -> &'static str {
    let n = values.len();
    if n < 2 {
        return "trivial";
    }
    let mut lo = values[0];
    let mut hi = lo;
    for &x in values.iter() {
        lo = lo.min(x);
        hi = hi.max(x);
    }
    let quotient = (hi - lo) / n as u64;
    let shift = u64::BITS - quotient.leading_zeros();
    let first = lo >> shift;
    let bin = |x: u64| ((x >> shift) - first) as usize;
    let last = bin(hi);
    if last != n - 1 {
        values.sort_unstable();
        return "range_fallback";
    }
    let mut occupied = vec![0u8; n];
    let mut placed = vec![0u64; n];
    let mut spill: Option<(usize, u64)> = None;
    for &x in values.iter() {
        let i = bin(x);
        if occupied[i] != 0 {
            if spill.is_none() {
                spill = Some((i, x));
                continue;
            }
            values.sort_unstable();
            return "collision_fallback";
        }
        occupied[i] = 1;
        placed[i] = x;
    }
    if let Some((i, extra)) = spill {
        let hole = occupied
            .iter()
            .position(|&v| v == 0)
            .expect("n inputs and one repeated address leave one empty cell");
        let a = i.min(hole);
        let b = i.max(hole);
        values[..a].copy_from_slice(&placed[..a]);
        let mut out = a;
        if i == a {
            values[out..out + 2].copy_from_slice(&[placed[i].min(extra), placed[i].max(extra)]);
            out += 2;
        }
        let middle = b - a - 1;
        values[out..out + middle].copy_from_slice(&placed[a + 1..b]);
        out += middle;
        if i == b {
            values[out..out + 2].copy_from_slice(&[placed[i].min(extra), placed[i].max(extra)]);
            out += 2;
        }
        values[out..].copy_from_slice(&placed[b + 1..]);
        return "repaired";
    }
    values.copy_from_slice(&placed);
    "placed"
}

#[cfg(test)]
mod tests {
    use super::sort;

    #[test]
    fn unsigned_extrema_duplicates_and_tiny() {
        let mut mixed = [u64::MAX, 0, 1 << 63, (1 << 63) - 1, 0];
        sort(&mut mixed);
        assert_eq!(mixed, [0, 0, (1 << 63) - 1, 1 << 63, u64::MAX]);
        assert_eq!(sort(&mut []), "trivial");
        assert_eq!(sort(&mut [u64::MAX]), "trivial");
    }
}
