use sha2::{Digest, Sha256};
use std::{env, fs, path::Path, time::Instant};

type Method = (&'static str, fn(&mut [u64]) -> &'static str);

fn compressed_counting(a: &mut [u64]) -> &'static str {
    if a.len() < 2 {
        return "na";
    }
    let mut lo = a[0];
    let mut hi = lo;
    let mut diff = 0;
    for &x in a.iter() {
        lo = lo.min(x);
        hi = hi.max(x);
        diff |= x ^ a[0];
    }
    if diff == 0 {
        return "na";
    }
    let shift = diff.trailing_zeros();
    let span = (hi - lo) >> shift;
    if span >= 4 * a.len() as u64 {
        a.sort_unstable();
        return "na";
    }
    let mut counts = vec![0usize; span as usize + 1];
    for &x in a.iter() {
        counts[((x - lo) >> shift) as usize] += 1;
    }
    let mut out = 0;
    for (i, count) in counts.into_iter().enumerate() {
        a[out..out + count].fill(lo + ((i as u64) << shift));
        out += count;
    }
    "na"
}

fn matched_bucket(a: &mut [u64]) -> &'static str {
    if a.len() < 2 {
        return "na";
    }
    let mut lo = a[0];
    let mut hi = lo;
    for &x in a.iter() {
        lo = lo.min(x);
        hi = hi.max(x);
    }
    let shift = u64::BITS - ((hi - lo) / a.len() as u64).leading_zeros();
    let bin = |x: u64| ((x >> shift) - (lo >> shift)) as usize;
    let mut ends = vec![0usize; bin(hi) + 1];
    for &x in a.iter() {
        ends[bin(x)] += 1;
    }
    let mut sum = 0;
    for v in &mut ends {
        let count = *v;
        *v = sum;
        sum += count;
    }
    let mut tmp = vec![0u64; a.len()];
    for &x in a.iter() {
        let i = bin(x);
        tmp[ends[i]] = x;
        ends[i] += 1;
    }
    let mut begin = 0;
    for end in ends {
        if end - begin > 1 {
            tmp[begin..end].sort_unstable();
        }
        begin = end;
    }
    a.copy_from_slice(&tmp);
    "na"
}

const METHODS: &[Method] = &[
    ("dyadic-strict", exact_slot_sort::sort),
    ("dyadic-one-spill", one_spill_sort::sort),
    ("dyadic-pair-buckets", twin_bucket_sort::sort),
    ("spacing-pair-sort", any_spacing_pair_sort::sort),
    ("mean-width-pair-sort", mean_width_pair_sort::sort),
    ("std-unstable", |a| {
        a.sort_unstable();
        "na"
    }),
    ("std-stable", |a| {
        a.sort();
        "na"
    }),
    ("radsort-0.1.1", |a| {
        radsort::sort(a);
        "na"
    }),
    ("compressed-counting", compressed_counting),
    ("matched-bucket", matched_bucket),
];

struct Random(u64);
impl Random {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
        z ^ (z >> 31)
    }
    fn shuffle<T>(&mut self, xs: &mut [T]) {
        for i in (1..xs.len()).rev() {
            let bound = (i + 1) as u64;
            let threshold = bound.wrapping_neg() % bound;
            let mut value = self.next();
            while value < threshold {
                value = self.next();
            }
            xs.swap(i, (value % bound) as usize);
        }
    }
}

fn assert_correct(input: &[u64]) {
    let mut expected = input.to_vec();
    expected.sort();
    for (name, sort) in METHODS {
        let mut actual = input.to_vec();
        sort(&mut actual);
        assert_eq!(actual, expected, "{}", name);
    }
}

fn expect_route(method: Method, input: &[u64], expected_route: &str) {
    let mut actual = input.to_vec();
    let mut expected = actual.clone();
    expected.sort();
    assert_eq!(method.1(&mut actual), expected_route, "{}", method.0);
    assert_eq!(actual, expected);
}

fn self_test() {
    for input in [
        vec![],
        vec![u64::MAX],
        vec![0, u64::MAX],
        vec![u64::MAX, 0, 1 << 63, (1 << 63) - 1],
        vec![0, 0, 0],
        vec![u64::MAX, u64::MAX, 0, 1 << 63],
        vec![10, 17, 14, 2, 1, 9],
    ] {
        assert_correct(&input);
    }
    let mut rng = Random(73923029);
    for k in 0..300 {
        let n = (rng.next() % 129) as usize;
        let vals: Vec<u64> = (0..n)
            .map(|i| match k % 4 {
                0 => rng.next(),
                1 => u64::MAX - (rng.next() % 40),
                2 => (1u64 << 63) - 4 + (rng.next() % 9),
                _ => 73 * i as u64 + rng.next() % 73,
            })
            .collect();
        assert_correct(&vals);
    }
    expect_route(METHODS[0], &[8, 0, 24, 16], "placed");
    expect_route(METHODS[0], &[8, 0, 24, 9], "collision_fallback");
    expect_route(METHODS[1], &[8, 0, 24, 9], "repaired");
    expect_route(METHODS[1], &[8, 0, 24, 8], "repaired");
    expect_route(METHODS[1], &[8, 0, 8, 8, 32], "collision_fallback");
    expect_route(METHODS[2], &[16, 0, 16, 0], "pairs");
    expect_route(METHODS[2], &[8, 0, 8, 8, 32], "collision_fallback");
    expect_route(METHODS[3], &[8, 0, 8, 8, 32], "collision_fallback");
    expect_route(METHODS[4], &[8, 0, 8, 8, 32], "collision_fallback");
}

struct Case<'a> {
    family: &'a str,
    n: usize,
    rep: usize,
    path: &'a str,
    sha: &'a str,
}

fn main() {
    self_test();
    let arg = env::args().nth(1).expect("supply manifest.csv or --check");
    if arg == "--check" {
        println!("Rust self-tests passed");
        return;
    }
    let manifest = Path::new(&arg);
    let base = manifest.parent().unwrap();
    let contents = fs::read_to_string(manifest).unwrap();
    let mut cases: Vec<_> = contents
        .lines()
        .skip(1)
        .map(|line| {
            let p: Vec<_> = line.split(',').collect();
            Case {
                family: p[0],
                n: p[1].parse().unwrap(),
                rep: p[2].parse().unwrap(),
                path: p[3],
                sha: p[4],
            }
        })
        .collect();
    Random(59163).shuffle(&mut cases);
    cases.sort_by_key(|c| c.rep);
    let mut order = Random(627853);
    println!("language,family,n,rep,method,elapsed_ns,route");
    for c in cases {
        let bytes = fs::read(base.join(c.path)).unwrap();
        assert_eq!(bytes.len(), 8 * c.n);
        assert_eq!(
            format!("{:x}", Sha256::digest(&bytes)),
            c.sha,
            "fixture hash"
        );
        let input: Vec<_> = bytes
            .chunks_exact(8)
            .map(|chunk| u64::from_le_bytes(chunk.try_into().unwrap()))
            .collect();
        let mut expected = input.clone();
        expected.sort();
        let mut methods = METHODS.to_vec();
        order.shuffle(&mut methods);
        for (name, sort) in methods {
            let mut actual = input.clone();
            let start = Instant::now();
            let route = sort(&mut actual);
            let elapsed = start.elapsed().as_nanos();
            assert_eq!(actual, expected, "{}/{}", c.family, name);
            if c.rep > 0 {
                println!(
                    "rust,{},{},{},{},{},{}",
                    c.family, c.n, c.rep, name, elapsed, route
                );
            }
        }
    }
}

#[cfg(test)]
mod route_checks;
