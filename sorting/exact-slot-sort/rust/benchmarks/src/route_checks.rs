use super::{Random, METHODS};
use std::collections::BTreeMap;

// Independent wider arithmetic and a frequency map, separate from candidate implementations.
fn expected(a: &[u64], m: usize) -> &'static str {
    let n = a.len();
    if n < 2 {
        return "trivial";
    }
    let lo = u128::from(*a.iter().min().unwrap());
    let hi = u128::from(*a.iter().max().unwrap());
    let q = (hi - lo) / n as u128;
    let width = match m {
        3 => 1 << (q + 1).ilog2(),
        4 => q + 1,
        _ => (q + 1).next_power_of_two(),
    };
    let mut frequencies = BTreeMap::new();
    for &x in a {
        let x = u128::from(x);
        let bin = if m == 4 {
            (x - lo) / width
        } else {
            x / width - lo / width
        };
        *frequencies.entry(bin).or_insert(0usize) += 1;
    }
    if m < 2 && frequencies.last_key_value().unwrap().0 != &((n - 1) as u128) {
        return "range_fallback";
    }
    let extras = n - frequencies.len();
    if (m == 0 && extras > 0)
        || (m == 1 && extras > 1)
        || (m >= 2 && frequencies.values().any(|&c| c > 2))
    {
        return "collision_fallback";
    }
    if extras == 0 {
        "placed"
    } else if m == 1 {
        "repaired"
    } else {
        "pairs"
    }
}

fn check(inputs: &[u64]) {
    let mut want = inputs.to_vec();
    want.sort();
    for (m, (name, sort)) in METHODS[..5].iter().enumerate() {
        let mut copy = inputs.to_vec();
        assert_eq!(sort(&mut copy), expected(inputs, m), "{name}: {inputs:?}");
        assert_eq!(copy, want, "{name}");
    }
}

#[test]
fn small_domain_and_seeded_extreme_routes() {
    let alphabet = [0, 3, 1 << 63, u64::MAX];
    for n in 0..=6 {
        for bits in 0..(1 << (2 * n)) {
            let v: Vec<_> = (0..n).map(|i| alphabet[(bits >> (2 * i)) & 3]).collect();
            check(&v);
        }
    }
    let mut random = Random(983441);
    for i in 0..400 {
        let n = 2 + (random.next() % 128) as usize;
        let base = random.next();
        let width = 1 + random.next() % 16384;
        let a: Vec<_> = (0..n)
            .map(|j| {
                if i % 2 == 0 {
                    random.next()
                } else {
                    base.wrapping_add(j as u64 * width)
                        .wrapping_add(random.next() % width)
                }
            })
            .collect();
        check(&a);
    }
}
