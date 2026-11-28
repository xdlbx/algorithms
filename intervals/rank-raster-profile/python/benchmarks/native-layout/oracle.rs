use rank_raster_profile::profile;
use std::collections::BTreeMap;

fn direct(keys: &[u64], width: u64) -> Vec<(usize, u64)> {
    let mut peaks = BTreeMap::new();
    for phase in 0..width {
        let mut bins: BTreeMap<u128, usize> = BTreeMap::new();
        for &key in keys {
            // Widen before adding. This oracle labels physical bins independently of the raster.
            let label = (u128::from(key) + u128::from(width - phase)) / u128::from(width);
            *bins.entry(label).or_default() += 1;
        }
        *peaks.entry(bins.values().copied().max().unwrap_or(0)).or_insert(0u64) += 1;
    }
    peaks.into_iter().collect()
}

fn main() {
    let mut cases = 0;
    for span in 0..=32u64 {
        for width in 1..=24 {
            for base in [0, 3, u64::MAX - span] {
                let end = base + span;
                for keys in [
                    vec![base, end],
                    vec![base, base, end],
                    vec![base, base + span / 2, end, end],
                ] {
                    let expected = direct(&keys, width);
                    let got = profile(&keys, width);
                    if got != expected {
                        eprintln!("layout mismatch span={span} width={width} keys={keys:?} expected={expected:?} got={got:?}");
                        std::process::exit(1);
                    }
                    cases += 1;
                }
            }
        }
    }
    println!("{cases} complete profiles matched the wide-integer oracle.");
}
