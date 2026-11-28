use peak_pair_profile::{aligned, profile, rank_unsectored, Profile};
use rank_raster_profile::{run, Method};
use std::{env, fs, hint::black_box, time::Instant};
mod controls;
type F = fn(&[u64], u64) -> Profile;
fn main() {
    let argv: Vec<String> = env::args().collect();
    let dir = std::path::Path::new(&argv[1]);
    let input = fs::read_to_string(&argv[2]).unwrap();
    println!("stage,source,id,w,worker,method,elapsed_ns,calls,verified,n,sha256,profile");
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
                "rank-lanes4" => |x, w| run(x, w, Method::Lanes4),
                "rank-lanes8" => |x, w| run(x, w, Method::Lanes8),
                "freq-lanes4" => |x, w| run(x, w, Method::Frequencies4),
                "freq-lanes8" => |x, w| run(x, w, Method::Frequencies8),
                "freq-banks4" => |x, w| run(x, w, Method::Bank4),
                "freq-banks8" => |x, w| run(x, w, Method::Bank8),
                "rank-run-ends" => |x, w| run(x, w, Method::RunEnds),
                "rank16" => |x, w| run(x, w, Method::Narrow),
                "rank16x8" => |x, w| run(x, w, Method::Narrow8),
                "freq16x8" => |x, w| run(x, w, Method::NarrowFreq8),
                "freq16x16" => |x, w| run(x, w, Method::NarrowFreq16),
                "rank16x16" => |x, w| run(x, w, Method::Narrow16),
                "freq16banks4" => |x, w| run(x, w, Method::NarrowBanks),
                "rank16-vector" => |x, w| run(x, w, Method::NarrowVec),
                "freq16-vector8" => |x, w| run(x, w, Method::NarrowVecFreq8),
                "rank16-skip" => |x, w| run(x, w, Method::Skip),
                "rank16-special" => |x, w| run(x, w, Method::Special),
                "rank16-special-skip" => rank_raster_profile::profile,
                "freq16-vector1" => |x, w| run(x, w, Method::FV1),
                "freq16-vector4" => |x, w| run(x, w, Method::FV4),
                "freq16-vector16" => |x, w| run(x, w, Method::FV16),
                "freq16-vector-banks4" => |x, w| run(x, w, Method::FVB),
                "freq16-special8" => |x, w| run(x, w, Method::FS8),
                "freq16-special4" => |x, w| run(x, w, Method::FS4),
                "rank-max" => |x, w| run(x, w, Method::Scatter),
                "rank-branch" => |x, w| run(x, w, Method::ScatterBranch),
                "rank-tile" => |x, w| run(x, w, Method::TileScatter),
                "frequency-prefix" => |x, w| run(x, w, Method::Frequencies),
                "sorted-fill" => |x, w| run(x, w, Method::SortedFill),
                "chronological-dense" => |x, w| run(x, w, Method::Sliding),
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
            let checked = f(&xs, w);
            assert_eq!(checked, expected);
            let profile_text = checked
                .iter()
                .map(|(h, n)| format!("{h}:{n}"))
                .collect::<Vec<_>>()
                .join("|");
            while calls < 5 || elapsed < 5_000_000 {
                let start = Instant::now();
                let actual = black_box(f)(black_box(&xs), w);
                elapsed += start.elapsed().as_nanos();
                assert_eq!(actual, expected);
                calls += 1;
            }
            println!(
                "{},{},{},{},{},{},{},{},yes,{},{},{}",
                cols[0],
                cols[1],
                cols[2],
                w,
                argv[3],
                name,
                elapsed,
                calls,
                xs.len(),
                cols[7],
                profile_text
            );
        }
    }
}
