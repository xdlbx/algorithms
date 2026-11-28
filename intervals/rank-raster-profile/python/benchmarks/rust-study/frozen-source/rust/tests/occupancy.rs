use rank_raster_profile::{run, Method};
use std::collections::BTreeMap;
fn check(x: &[u64], w: u64) {
    let mut h = BTreeMap::new();
    for p in 0..w {
        let mut counts = BTreeMap::new();
        for &v in x {
            *counts
                .entry((i128::from(v) - i128::from(p)).div_euclid(i128::from(w)))
                .or_insert(0usize) += 1;
        }
        *h.entry(counts.values().copied().max().unwrap_or(0))
            .or_insert(0u64) += 1;
    }
    let expected: Vec<_> = h.into_iter().collect();
    for m in [
        Method::Scatter,
        Method::ScatterBranch,
        Method::Skip,
        Method::Special,
        Method::SpecialSkip,
        Method::FV1,
        Method::FV4,
        Method::FV16,
        Method::FVB,
        Method::FS8,
        Method::FS4,
        Method::Narrow,
        Method::Narrow8,
        Method::NarrowFreq8,
        Method::NarrowFreq16,
        Method::Narrow16,
        Method::NarrowBanks,
        Method::NarrowVec,
        Method::NarrowVecFreq8,
        Method::Lanes4,
        Method::Lanes8,
        Method::Frequencies4,
        Method::Frequencies8,
        Method::Bank4,
        Method::Bank8,
        Method::RunEnds,
        Method::Frequencies,
        Method::SortedFill,
        Method::TileScatter,
        Method::Sliding,
    ] {
        assert_eq!(run(x, w, m), expected, "{x:?},w={w}");
    }
}
#[test]
fn exhaustive() {
    fn visit(x: &mut Vec<u64>, lo: u64) {
        for w in 1..=9 {
            check(x, w)
        }
        if x.len() < 6 {
            for v in lo..=7 {
                x.push(v);
                visit(x, v);
                x.pop();
            }
        }
    }
    visit(&mut Vec::new(), 0);
}
#[test]
fn high() {
    let m = u64::MAX;
    for w in [1, 63, 64, 65, 199] {
        check(&[m - 299, m - 160, m - 29, m - 29, m - 1, m], w);
        check(&[0, 0, m - 2, m], w);
    }
    for f in [
        Method::Scatter,
        Method::Frequencies,
        Method::Sliding,
        Method::TileScatter,
    ] {
        assert_eq!(run(&[0, m - 1], m, f), vec![(1, m - 1), (2, 1)]);
    }
}
