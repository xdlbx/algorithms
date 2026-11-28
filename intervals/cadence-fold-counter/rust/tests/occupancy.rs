use cadence_fold_counter::{count, count_runs, unfolded, word};
use std::collections::BTreeMap;

fn answer(xs: &[u64], w: u64, cap: usize) -> u64 {
    (0..w)
        .filter(|p| {
            let mut bins = BTreeMap::new();
            for x in xs {
                let rank = (i128::from(*x) - i128::from(*p)).div_euclid(i128::from(w));
                *bins.entry(rank).or_insert(0usize) += 1;
            }
            bins.values().all(|v| *v <= cap)
        })
        .count() as u64
}
fn evaluate(xs: &[u64], w: u64, c: usize, want: u64) {
    for f in [count, count_runs, unfolded, word] {
        assert_eq!(f(xs, w, c), want, "{xs:?}, {w}, {c}");
    }
}
fn visit(xs: &mut Vec<u64>, start: u64) {
    for w in 1..=8 {
        for c in 1..=4 {
            evaluate(xs, w, c, answer(xs, w, c));
        }
    }
    if xs.len() < 5 {
        for x in start..=5 {
            xs.push(x);
            visit(xs, x);
            xs.pop();
        }
    }
}
#[test]
fn every_small_multiset() {
    visit(&mut Vec::new(), 0);
}
#[test]
fn large_coordinates_and_widths() {
    let max = u64::MAX;
    for x in [
        [0, 3, 7, 11],
        [max - 11, max - 8, max - 4, max],
        [0, 2, 12, 15],
        [2, 2, max - 1, max],
    ] {
        for w in [1, 7, 63, 64, 65, 127] {
            for c in 1..=5 {
                evaluate(&x, w, c, answer(&x, w, c));
            }
        }
    }
    evaluate(&[0, max], max, 1, max);
    evaluate(&[1, max], max, 1, max - 1);
    evaluate(&[0, 0, max], max, 1, 0);
    evaluate(&[max - 2, max - 1, max], max, 2, 2);
}
#[test]
fn invalid_parameters() {
    assert!(std::panic::catch_unwind(|| count(&[], 0, 1)).is_err());
    assert!(std::panic::catch_unwind(|| count(&[], 1, 0)).is_err());
}
