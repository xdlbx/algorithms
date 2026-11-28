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
    let bins = last + 1;
    let mut count = vec![0u8; bins];
    let mut lower = vec![0u64; bins];
    let mut upper = vec![0u64; bins];
    let mut pairs = false;
    for &x in values.iter() {
        let i = bin(x);
        match count[i] {
            0 => {
                lower[i] = x;
                count[i] = 1;
            }
            1 => {
                let prev = lower[i];
                lower[i] = prev.min(x);
                upper[i] = prev.max(x);
                count[i] = 2;
                pairs = true;
            }
            _ => {
                values.sort_unstable();
                return "collision_fallback";
            }
        }
    }
    let mut out = 0;
    for (i, &occupied) in count.iter().enumerate() {
        if occupied > 0 {
            values[out] = lower[i];
            out += 1;
        }
        if occupied == 2 {
            values[out] = upper[i];
            out += 1;
        }
    }
    if pairs {
        "pairs"
    } else {
        "placed"
    }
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
