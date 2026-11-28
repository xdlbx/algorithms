use peak_pair_profile::{aligned, profile, rank_unsectored, Profile};
use std::collections::BTreeMap;
fn oracle(x: &[u64], w: u64) -> Profile {
    let mut h = BTreeMap::new();
    for p in 0..w {
        let mut counts = BTreeMap::new();
        for &v in x {
            *counts
                .entry((i128::from(v) - i128::from(p)).div_euclid(i128::from(w)))
                .or_insert(0usize) += 1;
        }
        *h.entry(counts.values().max().copied().unwrap_or(0))
            .or_insert(0) += 1;
    }
    h.into_iter().collect()
}
fn check(x: &[u64], w: u64, e: &Profile) {
    let methods: [fn(&[u64], u64) -> Profile; 4] = [
        profile,
        rank_unsectored,
        |x, w| aligned(x, w, true),
        |x, w| aligned(x, w, false),
    ];
    for f in methods {
        assert_eq!(&f(x, w), e, "{x:?}, {w}");
    }
}
#[test]
fn exhaustive() {
    fn visit(xs: &mut Vec<u64>, min: u64) {
        for w in 1..=8 {
            check(xs, w, &oracle(xs, w));
        }
        if xs.len() < 6 {
            for v in min..=7 {
                xs.push(v);
                visit(xs, v);
                xs.pop();
            }
        }
    }
    visit(&mut Vec::new(), 0);
}
#[test]
fn extreme_and_sector_paths() {
    let m = u64::MAX;
    for xs in [
        vec![m - 20, m - 6, m - 6, m],
        vec![0, 0, m - 120, m - 10, m - 1, m],
        (0..80).map(|i| i * i + 3 * i).collect(),
    ] {
        for w in [1, 63, 64, 65, 127, 199] {
            check(&xs, w, &oracle(&xs, w));
        }
    }
    check(&[0, m], m, &vec![(1, m)]);
    check(&[0, 0, m, m], m, &vec![(2, m)]);
    check(&[0, m - 1], m, &vec![(1, m - 1), (2, 1)]);
}
#[test]
#[should_panic]
fn invalid() {
    profile(&[], 0);
}
