use phase_window_counter::{count, next_residue};
use sha2::{Digest, Sha256};
use std::collections::HashMap;
use std::hint::black_box;
use std::{env, fs, path::Path, time::Instant};

type Counter = fn(&[u64], u64, usize) -> u64;

fn events(keys: &[u64], w: u64, c: usize) -> u64 {
    if keys.len() <= c {
        return w;
    }
    let mut plus = Vec::with_capacity(keys.len() - c);
    let mut minus = Vec::with_capacity(keys.len() - c);
    let mut cover = 0i64;
    for (&x, &y) in keys.iter().zip(&keys[c..]) {
        if y == x {
            return 0;
        }
        if y - x >= w {
            continue;
        }
        let (a, b) = (next_residue(y, w), next_residue(x, w));
        cover += i64::from(a > b);
        plus.push(a);
        minus.push(b);
    }
    plus.sort_unstable();
    minus.sort_unstable();
    let (mut i, mut j, mut last, mut valid) = (0, 0, 0, 0);
    while i < plus.len() || j < minus.len() {
        let next = plus
            .get(i)
            .copied()
            .unwrap_or(w)
            .min(minus.get(j).copied().unwrap_or(w));
        if cover == 0 {
            valid += next - last;
        }
        while plus.get(i) == Some(&next) {
            cover += 1;
            i += 1;
        }
        while minus.get(j) == Some(&next) {
            cover -= 1;
            j += 1;
        }
        last = next;
    }
    if cover == 0 {
        valid += w - last;
    }
    valid
}

fn dense(keys: &[u64], w: u64, c: usize) -> u64 {
    if keys.len() <= c {
        return w;
    }
    let mut delta = vec![0i64; w as usize];
    let mut cover = 0;
    for (&x, &y) in keys.iter().zip(&keys[c..]) {
        if y == x {
            return 0;
        }
        if y - x >= w {
            continue;
        }
        let (a, b) = (next_residue(y, w) as usize, next_residue(x, w) as usize);
        cover += i64::from(a > b);
        delta[a] += 1;
        delta[b] -= 1;
    }
    let mut valid = 0;
    for d in delta {
        cover += d;
        if cover == 0 {
            valid += 1;
        }
    }
    valid
}

fn clear_range(bits: &mut [u64], start: usize, end: usize, remaining: &mut u64) {
    if start >= end {
        return;
    }
    let first = start / 64;
    let last = (end - 1) / 64;
    for (j, word) in bits[first..=last].iter_mut().enumerate() {
        let i = first + j;
        let left = if i == first { start % 64 } else { 0 };
        let right = if i == last { (end - 1) % 64 + 1 } else { 64 };
        let mask = (u64::MAX << left) & (u64::MAX >> (64 - right));
        *remaining -= (*word & mask).count_ones() as u64;
        *word &= !mask;
    }
}
fn bitset(keys: &[u64], w: u64, c: usize) -> u64 {
    if keys.len() <= c {
        return w;
    }
    let mut bits = vec![u64::MAX; (w as usize).div_ceil(64)];
    let mut remain = w;
    for (&x, &y) in keys.iter().zip(&keys[c..]) {
        if x == y {
            return 0;
        }
        if y - x >= w {
            continue;
        }
        let a = next_residue(x, w) as usize;
        let b = (y % w) as usize;
        if a <= b {
            clear_range(&mut bits, 0, a, &mut remain);
            clear_range(&mut bits, b + 1, w as usize, &mut remain);
        } else {
            clear_range(&mut bits, b + 1, a, &mut remain);
        }
        if remain == 0 {
            break;
        }
    }
    remain
}

fn brute(keys: &[u64], w: u64, c: usize) -> u64 {
    let mut valid = 0;
    for phase in 0..w {
        let mut previous = None;
        let mut run = 0;
        for &x in keys {
            let bin = if x < phase {
                -1
            } else {
                i128::from((x - phase) / w)
            };
            run = if previous == Some(bin) { run + 1 } else { 1 };
            if run > c {
                break;
            }
            previous = Some(bin);
        }
        if run <= c {
            valid += 1;
        }
    }
    valid
}

// Independent oracle: record per-key bin transitions rather than pairs of keys.
fn occupancy(keys: &[u64], w: u64, c: usize) -> u64 {
    if keys.len() <= c {
        return w;
    }
    let mut sizes: HashMap<i128, usize> = HashMap::with_capacity(keys.len());
    let mut moves = Vec::with_capacity(keys.len());
    let mut over = 0;
    for &x in keys {
        let bin = i128::from(x / w);
        let size = sizes.entry(bin).or_default();
        if *size == c {
            over += 1;
        }
        *size += 1;
        let phase = next_residue(x, w);
        if phase != 0 {
            moves.push((phase, bin));
        }
    }
    moves.sort_unstable();
    let mut result = 0;
    let mut last = 0;
    let mut idx = 0;
    while idx < moves.len() {
        let phase = moves[idx].0;
        if over == 0 {
            result += phase - last;
        }
        while idx < moves.len() && moves[idx].0 == phase {
            let bin = moves[idx].1;
            let old = sizes.get_mut(&bin).unwrap();
            *old -= 1;
            if *old == c {
                over -= 1;
            }
            if *old == 0 {
                sizes.remove(&bin);
            }
            let dst = sizes.entry(bin - 1).or_default();
            if *dst == c {
                over += 1;
            }
            *dst += 1;
            idx += 1;
        }
        last = phase;
    }
    if over == 0 {
        result += w - last;
    }
    result
}

const METHODS: &[(&str, Counter)] = &[
    ("phase-window-counter", count),
    ("sparse-event-sweep", events),
    ("key-occupancy-sweep", occupancy),
    ("dense-difference", dense),
    ("bitset", bitset),
    ("direct-enumeration", brute),
];
fn eligible(name: &str, n: usize, w: u64) -> bool {
    match name {
        "dense-difference" | "bitset" => w <= 1 << 20,
        "direct-enumeration" => w <= 4096 && n as u128 * w as u128 <= 2_000_000,
        _ => true,
    }
}
struct Random(u64);
impl Random {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
        z ^ (z >> 31)
    }
    fn shuffle<T>(&mut self, x: &mut [T]) {
        for i in (1..x.len()).rev() {
            let j = (self.next() % (i as u64 + 1)) as usize;
            x.swap(i, j);
        }
    }
}
fn verify(a: &[u64], w: u64, c: usize) {
    let want = occupancy(a, w, c);
    for &(name, f) in METHODS {
        if eligible(name, a.len(), w) {
            assert_eq!(f(a, w, c), want, "{name} {a:?} w={w} c={c}");
        }
    }
}
fn self_test() {
    for n in 0..=8 {
        for mask in 0..(1 << n) {
            let mut a = vec![0; n];
            let mut x = 0;
            for (j, v) in a.iter_mut().enumerate() {
                x += ((mask >> j) & 1) as u64;
                *v = x;
            }
            for c in 1..=3 {
                for w in 1..=10 {
                    verify(&a, w, c);
                }
            }
        }
    }
    let mut rng = Random(454713);
    for i in 0..600 {
        let n = 1 + (rng.next() % 32) as usize;
        let mut a: Vec<_> = (0..n).map(|_| rng.next()).collect();
        a.sort_unstable();
        let widths = [1, 2, 47, 1 << 63, u64::MAX - 1, u64::MAX];
        verify(&a, widths[i % 6], 1 + (rng.next() % 4) as usize);
    }
    for w in [1, 2, 7, (1 << 63) - 1, 1 << 63, u64::MAX - 1, u64::MAX] {
        for c in 1..=4 {
            verify(
                &[
                    0,
                    0,
                    1,
                    (1 << 63) - 1,
                    1 << 63,
                    u64::MAX - 1,
                    u64::MAX,
                    u64::MAX,
                ],
                w,
                c,
            );
        }
    }
}

struct Case<'a> {
    family: &'a str,
    n: usize,
    w: u64,
    c: usize,
    rep: usize,
    path: &'a str,
    sha: &'a str,
}

// Select the first power-of-two batch spanning at least one millisecond.
// Time all result checks in the same way, then verify the batch outside the timer.
fn measure_batch(f: Counter, keys: &[u64], w: u64, c: usize, expected: u64) -> (u64, u128) {
    let mut calls = 1u64;
    loop {
        let mut mismatch = 0u64;
        let start = Instant::now();
        for _ in 0..calls {
            let value = f(black_box(keys), black_box(w), black_box(c));
            mismatch |= black_box(value) ^ expected;
        }
        let elapsed = start.elapsed().as_nanos();
        assert_eq!(
            mismatch, 0,
            "batched result disagrees with occupancy oracle"
        );
        if elapsed >= 1_000_000 {
            return (calls, elapsed);
        }
        calls = calls.checked_mul(2).expect("clock did not advance");
    }
}

fn main() {
    self_test();
    let mut args = env::args().skip(1);
    let arg = args
        .next()
        .expect("pass manifest.csv, --batch-short manifest.csv, or --check");
    if arg == "--check" {
        println!("Rust phase checks passed");
        return;
    }
    let batched = arg == "--batch-short";
    let manifest = if batched {
        args.next().expect("--batch-short requires manifest.csv")
    } else {
        arg
    };
    assert!(args.next().is_none(), "unexpected extra arguments");
    let path = Path::new(&manifest);
    let base = path.parent().unwrap();
    let lines = fs::read_to_string(path).unwrap();
    let mut cases: Vec<_> = lines
        .lines()
        .skip(1)
        .map(|s| {
            let p: Vec<_> = s.split(',').collect();
            Case {
                family: p[0],
                n: p[1].parse().unwrap(),
                w: p[2].parse().unwrap(),
                c: p[3].parse().unwrap(),
                rep: p[4].parse().unwrap(),
                path: p[5],
                sha: p[6],
            }
        })
        .collect();
    if batched {
        cases.retain(|case| {
            matches!(
                (case.family, case.n),
                ("disjoint_windows", 8192) | ("duplicate_cluster", 1024)
            )
        });
        for family in ["disjoint_windows", "duplicate_cluster"] {
            let mut reps: Vec<_> = cases
                .iter()
                .filter(|case| case.family == family)
                .map(|case| case.rep)
                .collect();
            reps.sort_unstable();
            assert_eq!(
                reps,
                [0, 1, 2, 3, 4],
                "incomplete short-call study: {family}"
            );
        }
    }
    Random(59163).shuffle(&mut cases);
    cases.sort_by_key(|c| c.rep);
    let mut rng = Random(627853);
    if batched {
        println!(
            "language,family,n,w,c,rep,method,batch_calls,batch_elapsed_ns,ns_per_call,result"
        );
    } else {
        println!("language,family,n,w,c,rep,method,elapsed_ns,route,result");
    }
    for c in cases {
        let b = fs::read(base.join(c.path)).unwrap();
        assert_eq!(b.len(), 8 * c.n);
        assert_eq!(format!("{:x}", Sha256::digest(&b)), c.sha);
        let a: Vec<_> = b
            .chunks_exact(8)
            .map(|s| u64::from_le_bytes(s.try_into().unwrap()))
            .collect();
        assert!(a.is_sorted());
        let expected = occupancy(&a, c.w, c.c);
        assert_eq!(events(&a, c.w, c.c), expected);
        let mut order = METHODS.to_vec();
        rng.shuffle(&mut order);
        for (name, f) in order {
            if !eligible(name, c.n, c.w) {
                continue;
            }
            if batched {
                let (calls, total_ns) = measure_batch(f, &a, c.w, c.c, expected);
                if c.rep > 0 {
                    println!(
                        "rust,{},{},{},{},{},{},{},{},{:.6},{}",
                        c.family,
                        c.n,
                        c.w,
                        c.c,
                        c.rep,
                        name,
                        calls,
                        total_ns,
                        total_ns as f64 / calls as f64,
                        expected
                    );
                }
                continue;
            }
            let start = Instant::now();
            let value = f(&a, c.w, c.c);
            let elapsed = start.elapsed().as_nanos();
            assert_eq!(value, expected, "{name}, {}", c.family);
            if c.rep > 0 {
                println!(
                    "rust,{},{},{},{},{},{},{},na,{}",
                    c.family, c.n, c.w, c.c, c.rep, name, elapsed, value
                );
            }
        }
    }
}

#[cfg(test)]
mod tests {
    #[test]
    fn every_baseline_matches_occupancy() {
        super::self_test();
    }
}
