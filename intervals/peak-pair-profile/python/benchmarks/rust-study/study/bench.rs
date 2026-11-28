use peak_pair_profile::{aligned, profile, rank_unsectored, Profile};
use std::{env, fs, hint::black_box, time::Instant};
mod controls;
type F = fn(&[u64], u64) -> Profile;
fn main() {
    let argv: Vec<String> = env::args().collect();
    let dir = std::path::Path::new(&argv[1]);
    let input = fs::read_to_string(&argv[2]).unwrap();
    println!("stage,source,id,w,worker,method,elapsed_ns,calls,verified");
    for line in input.lines().skip(1) {
        let cols: Vec<_> = line.split(',').collect();
        let w: u64 = cols[3].parse().unwrap();
        let raw = fs::read(dir.join(cols[4])).unwrap();
        let xs: Vec<u64> = raw
            .chunks_exact(8)
            .map(|b| u64::from_le_bytes(b.try_into().unwrap()))
            .collect();
        let expected: Profile = cols[5]
            .split('|')
            .map(|v| {
                let (m, n) = v.split_once(':').unwrap();
                (m.parse().unwrap(), n.parse().unwrap())
            })
            .collect();
        for name in cols[6].split('|') {
            let f: F = match name {
                "rank-sectors" => profile,
                "rank-global" => rank_unsectored,
                "aligned-prune" => |x, w| aligned(x, w, true),
                "all-pairs" => |x, w| aligned(x, w, false),
                "threshold-windows" => peak_pair_profile::windows,
                "static-bin-table" => |x, w| peak_pair_profile::dense_hist(x, w, controls::points),
                "isolated-cluster" => controls::isolated,
                "point-sweep" => controls::points,
                "folded-envelope" => controls::envelope,
                "physical" => controls::direct,
                _ => panic!(),
            };
            let mut calls = 0u64;
            let mut elapsed = 0u128;
            // Per-fixture correctness warm-up followed by at least five calls
            // and five milliseconds of aggregate same-input sampling.
            assert_eq!(f(&xs, w), expected);
            while calls < 5 || elapsed < 5_000_000 {
                let start = Instant::now();
                let actual = black_box(f)(black_box(&xs), w);
                elapsed += start.elapsed().as_nanos();
                assert_eq!(actual, expected);
                calls += 1;
            }
            println!(
                "{},{},{},{},{},{},{},{},yes",
                cols[0], cols[1], cols[2], w, argv[3], name, elapsed, calls
            );
        }
    }
}
