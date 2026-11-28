//! Full-contract baselines for sorting arbitrary unsigned 64-bit keys in place.

fn bounds(values: &[u64]) -> (u64, u64) {
    let mut lo = values[0];
    let mut hi = lo;
    for &value in &values[1..] {
        lo = lo.min(value);
        hi = hi.max(value);
    }
    (lo, hi - lo)
}

fn fallback(values: &mut [u64]) -> &'static str {
    values.sort_unstable();
    "fallback"
}

#[inline]
fn mark(words: &mut [u64], index: u64) -> bool {
    let word = &mut words[(index >> 6) as usize];
    let mask = 1u64 << (index & 63);
    let fresh = *word & mask == 0;
    *word |= mask;
    fresh
}

fn emit(values: &mut [u64], words: &[u64], lo: u64, step: u64) {
    let mut out = 0;
    for (i, &bits) in words.iter().enumerate() {
        let mut word = bits;
        while word != 0 {
            let rank = ((i as u64) << 6) + u64::from(word.trailing_zeros());
            values[out] = lo + rank * step;
            out += 1;
            word &= word - 1;
        }
    }
}

/// One 64-bit bitmap word per input at most. A repeated key or wider range
/// falls back with the original slice still intact.
pub fn bounded_bitmap(values: &mut [u64]) -> &'static str {
    if values.len() < 2 {
        return "trivial";
    }
    let (lo, span) = bounds(values);
    if span == 0 {
        return "all_equal";
    }
    let last_word = span >> 6;
    if last_word >= values.len() as u64 {
        return fallback(values);
    }
    let mut words = vec![0; last_word as usize + 1];
    for &value in values.iter() {
        if !mark(&mut words, value - lo) {
            return fallback(values);
        }
    }
    emit(values, &words, lo, 1);
    "unique_bitmap"
}

/// Direct counting including multiplicities. The span and allocation guards
/// are expressed without multiplying the input length by the budget.
pub fn fitted_counting(values: &mut [u64]) -> &'static str {
    if values.len() < 2 {
        return "trivial";
    }
    let (lo, span) = bounds(values);
    if span == 0 {
        return "all_equal";
    }
    let max_bins = (isize::MAX as usize) / std::mem::size_of::<usize>();
    if span / 16 >= values.len() as u64 || span >= max_bins as u64 {
        return fallback(values);
    }
    let mut counts = vec![0usize; span as usize + 1];
    for &value in values.iter() {
        counts[(value - lo) as usize] += 1;
    }
    let mut out = 0;
    for (rank, count) in counts.into_iter().enumerate() {
        values[out..out + count].fill(lo + rank as u64);
        out += count;
    }
    "direct_counting"
}

#[inline]
fn odd_inverse(odd: u64) -> u64 {
    // An odd integer is its own inverse modulo eight. Newton lifting doubles
    // the number of correct low bits on each iteration.
    let mut inverse = odd;
    for _ in 0..5 {
        inverse = inverse.wrapping_mul(2u64.wrapping_sub(odd.wrapping_mul(inverse)));
    }
    inverse
}

pub fn progression(values: &mut [u64]) -> &'static str {
    let n = values.len();
    if n < 2 {
        return "trivial";
    }
    let (lo, span) = bounds(values);
    if span == 0 {
        return "all_equal";
    }
    let gaps = n as u64 - 1;
    let step = span / gaps;
    if step == 0 || step * gaps != span {
        return fallback(values);
    }
    let shift = step.trailing_zeros();
    let low_mask = (1u64 << shift) - 1;
    let inverse = odd_inverse(step >> shift);
    let mut seen = vec![0; (n - 1) / 64 + 1];
    for &value in values.iter() {
        let delta = value - lo;
        let rank = (delta >> shift).wrapping_mul(inverse);
        // rank < n bounds step*rank by span. An exact low-bit shift plus
        // congruence modulo 2^64 therefore verifies the proposed rank.
        if delta & low_mask != 0 || rank >= n as u64 || !mark(&mut seen, rank) {
            return fallback(values);
        }
    }
    for (i, value) in values.iter_mut().enumerate() {
        *value = lo + i as u64 * step;
    }
    "verified_progression"
}

fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

/// Divide out the full greatest common divisor before allocating the bitmap.
/// The discovery pass proves exact divisibility for every input key.
pub fn gcd_bitmap(values: &mut [u64]) -> &'static str {
    if values.len() < 2 {
        return "trivial";
    }
    let (lo, span) = bounds(values);
    if span == 0 {
        return "all_equal";
    }
    let mut step = span;
    for &value in values.iter() {
        step = gcd(value - lo, step);
        if step == 1 {
            break;
        }
    }
    let last_word = (span / step) >> 6;
    if last_word >= values.len() as u64 {
        return fallback(values);
    }
    let shift = step.trailing_zeros();
    let inverse = odd_inverse(step >> shift);
    let mut words = vec![0; last_word as usize + 1];
    for &value in values.iter() {
        let rank = ((value - lo) >> shift).wrapping_mul(inverse);
        if !mark(&mut words, rank) {
            return fallback(values);
        }
    }
    emit(values, &words, lo, step);
    "gcd_bitmap"
}

#[cfg(test)]
mod tests {
    use super::*;

    fn compare(input: &[u64]) {
        let mut expected = input.to_vec();
        expected.sort_unstable();
        for sort in [bounded_bitmap, fitted_counting, progression, gcd_bitmap] {
            let mut actual = input.to_vec();
            sort(&mut actual);
            assert_eq!(actual, expected);
        }
    }

    #[test]
    fn unsigned_extrema_duplicates_and_native_fallbacks() {
        let words = [0, 1, (1u64 << 63) - 1, 1u64 << 63, u64::MAX - 1, u64::MAX];
        for len in 0..=5u32 {
            for mut code in 0..6usize.pow(len) {
                let mut values = Vec::new();
                for _ in 0..len {
                    values.push(words[code % 6]);
                    code /= 6;
                }
                compare(&values);
            }
        }
    }

    #[test]
    fn exact_odd_even_and_very_large_strides() {
        for step in [
            1,
            2,
            3,
            60,
            257,
            1u64 << 32,
            (1u64 << 40) + 1,
            u64::MAX / 192,
        ] {
            for n in [3, 63, 64, 65, 129, 193] {
                let last = (n as u64 - 1) * step;
                for low in [0, u64::MAX - last] {
                    let mut a: Vec<_> = (0..n).rev().map(|i| low + i as u64 * step).collect();
                    compare(&a);
                    assert_eq!(progression(&mut a), "verified_progression");
                    assert_eq!(gcd_bitmap(&mut a), "gcd_bitmap");
                    a[1] = a[0];
                    compare(&a);
                    assert_eq!(gcd_bitmap(&mut a), "fallback");
                }
            }
        }
    }
}
