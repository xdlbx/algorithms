// Single-method worker for the frozen Linux x86-64 Rank Raster replication.
use rank_raster_profile::{profile, run, Method};
use std::{
    env, fs,
    hint::black_box,
    time::{Duration, Instant},
};

type Profile = Vec<(usize, u64)>;
type Kernel = fn(&[u64], u64) -> Profile;

#[cfg(target_arch = "x86_64")]
fn prefix_sse2(counters: &mut [u16]) {
    use std::arch::x86_64::*;
    // SSE2 is mandatory on x86-64. Each loop has eight readable/writable u16s.
    // No prefix exceeds u16::MAX because the dispatcher bounds the event count.
    unsafe {
        let mut carry = _mm_setzero_si128();
        let mut chunks = counters.chunks_exact_mut(8);
        for group in &mut chunks {
            let mut lanes = _mm_loadu_si128(group.as_ptr().cast());
            lanes = _mm_add_epi16(lanes, _mm_slli_si128::<2>(lanes));
            lanes = _mm_add_epi16(lanes, _mm_slli_si128::<4>(lanes));
            lanes = _mm_add_epi16(lanes, _mm_slli_si128::<8>(lanes));
            lanes = _mm_add_epi16(lanes, carry);
            _mm_storeu_si128(group.as_mut_ptr().cast(), lanes);
            carry = _mm_shuffle_epi32::<0xff>(_mm_shufflehi_epi16::<0xff>(lanes));
        }
        let mut last = _mm_extract_epi16::<7>(carry) as u16;
        for value in chunks.into_remainder() {
            last += *value;
            *value = last;
        }
    }
}

#[cfg(not(target_arch = "x86_64"))]
fn prefix_sse2(_: &mut [u16]) {
    panic!("the explicit8-u16-sse2 comparator requires x86-64");
}

// Fixed eight independent cursors target a shared u16 frequency histogram.
// Both new controls use this same addressing, output fold and allocation path.
fn explicit8<const SSE: bool>(xs: &[u64], width: u64) -> Profile {
    assert!(width > 0);
    if xs.is_empty() {
        return vec![(0, width)];
    }
    let base = xs[0];
    let span = xs[xs.len() - 1] - base;
    let shape = span
        .checked_add(2)
        .and_then(|size| size.div_ceil(width).checked_mul(width));
    let Some(shape) = shape.filter(|&s| {
        xs.len() <= u16::MAX as usize && s <= 4_000_000 && s <= 16 * xs.len() as u64 + 256
    }) else {
        return run(xs, width, Method::Frequencies8);
    };
    let size = shape as usize;
    let width = width as usize;
    let padded = size.next_power_of_two();
    let mask = padded - 1;
    let mut table = vec![0u16; padded];
    let stride = xs.len() / 8;
    let limit = stride * 8;
    let [a, b, c, d, e, f, g, h]: [&[u64]; 8] =
        std::array::from_fn(|i| &xs[i * stride..(i + 1) * stride]);
    macro_rules! add {
        ($key:expr) => {{
            let ix = ($key.wrapping_sub(base).wrapping_add(1) as usize) & mask;
            // The mask is always less than the actual allocated length.
            unsafe {
                *table.get_unchecked_mut(ix) += 1;
            }
        }};
    }
    for i in 0..stride {
        add!(a[i]);
        add!(b[i]);
        add!(c[i]);
        add!(d[i]);
        add!(e[i]);
        add!(f[i]);
        add!(g[i]);
        add!(h[i]);
    }
    for &key in &xs[limit..] {
        add!(key);
    }
    let cdf = &mut table[..size];
    if SSE {
        prefix_sse2(cdf);
    } else {
        let mut rank = 0;
        for count in cdf.iter_mut() {
            rank += *count;
            *count = rank;
        }
    }
    let mut rows = cdf.chunks_exact(width);
    let mut left = rows.next().unwrap();
    let mut peaks = left.to_vec();
    for right in rows {
        for ((p, &l), &r) in peaks.iter_mut().zip(left).zip(right) {
            *p = (*p).max(r - l);
        }
        left = right;
    }
    let n = xs.len() as u16;
    for (p, &v) in peaks.iter_mut().zip(left) {
        *p = (*p).max(n - v);
    }
    let mut hist = vec![0u64; usize::from(*peaks.iter().max().unwrap()) + 1];
    for p in peaks {
        hist[usize::from(p)] += 1;
    }
    hist.into_iter()
        .enumerate()
        .filter(|entry| entry.1 > 0)
        .collect()
}

fn resolve(name: &str) -> Kernel {
    match name {
        "package-rank" => profile,
        "freq16x8" => |x, w| run(x, w, Method::NarrowFreq8),
        "freq16x16" => |x, w| run(x, w, Method::NarrowFreq16),
        "freq16-vector8" => |x, w| run(x, w, Method::NarrowVecFreq8),
        "freq16-special4" => |x, w| run(x, w, Method::FS4),
        "freq16-special8" => |x, w| run(x, w, Method::FS8),
        "freq-lanes4" => |x, w| run(x, w, Method::Frequencies4),
        "freq-lanes8" => |x, w| run(x, w, Method::Frequencies8),
        "explicit8-u16" => explicit8::<false>,
        "explicit8-u16-sse2" => explicit8::<true>,
        _ => panic!("unknown study method {name}"),
    }
}
fn main() {
    let args: Vec<String> = env::args().collect();
    assert_eq!(
        args.len(),
        5,
        "arguments: FILE.u64le WIDTH ORACLE PROFILE_METHOD"
    );
    let bytes = fs::read(&args[1]).expect("read input");
    assert_eq!(bytes.len() % 8, 0);
    let xs: Vec<u64> = bytes
        .chunks_exact(8)
        .map(|v| u64::from_le_bytes(v.try_into().unwrap()))
        .collect();
    assert!(xs.windows(2).all(|w| w[0] <= w[1]));
    let width: u64 = args[2].parse().expect("positive integer width");
    assert!(width > 0);
    let oracle = if args[3].contains(':') {
        args[3].clone()
    } else {
        fs::read_to_string(&args[3]).expect("read oracle")
    };
    let expected: Profile = oracle
        .trim()
        .split('|')
        .map(|v| {
            let (h, n) = v.split_once(':').expect("peak:count");
            (h.parse().unwrap(), n.parse().unwrap())
        })
        .collect();
    let method = resolve(&args[4]);
    assert_eq!(method(&xs, width), expected);
    let mut elapsed = Duration::ZERO;
    let mut calls = 0;
    while calls < 8 || elapsed < Duration::from_millis(5) {
        let start = Instant::now();
        let result = black_box(method)(black_box(&xs), black_box(width));
        elapsed += start.elapsed();
        assert_eq!(result, expected);
        calls += 1;
    }
    println!("{},{}", elapsed.as_nanos(), calls);
}
