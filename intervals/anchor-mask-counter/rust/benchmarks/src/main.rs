use sha2::{Digest, Sha256};
use std::collections::HashMap;
use std::hint::black_box;
use std::io::{BufWriter, Write};
use std::path::Path;
use std::{env, fs, time::Instant};

mod projected;
mod controls {
    #![allow(dead_code)]
    include!("../../../../phase-window-counter/rust/src/bin/bench.rs");
    pub const EVENTS: Counter = events;
    pub const DENSE: Counter = dense;
    pub const BITSET: Counter = bitset;
    pub const DIRECT: Counter = brute;
}

type Counter = fn(&[u64], u64, usize) -> u64;

fn scalar(keys: &[u64], w: u64, c: usize) -> u64 {
    projected::dispatch(keys, w, c, scalar_anchored)
}

fn scalar_anchored(keys: &[u64], w: u64, c: usize, mut phase: u64, length: u64) -> u64 {
    let mut valid = 0;
    for _ in 0..length {
        let ok = keys.iter().zip(&keys[c..]).all(|(&x, &y)| {
            let gap = y-x;
            if gap >= w { return true; }
            let r = x % w;
            let distance = if phase > r { phase-r } else { w-(r-phase) };
            distance <= gap
        });
        valid += u64::from(ok);
        phase = if phase == w-1 { 0 } else { phase+1 };
    }
    valid
}

fn main() {
    let args: Vec<_> = env::args().collect();
    let dir = Path::new(&args[1]);
    let mut out = BufWriter::new(fs::File::create(&args[2]).unwrap());
    writeln!(out, "language,family,n,w,c,rep,method,order,elapsed_ns,calls,result").unwrap();
    let mut batches = HashMap::new();
    for line in fs::read_to_string(dir.join("schedule.csv")).unwrap().lines().skip(1) {
        let f: Vec<_> = line.split(',').collect();
        let n: usize = f[1].parse().unwrap();
        let w: u64 = f[2].parse().unwrap();
        let c: usize = f[3].parse().unwrap();
        let rep: usize = f[4].parse().unwrap();
        let expected: u64 = f[7].parse().unwrap();
        let raw = fs::read(dir.join(f[5])).unwrap();
        assert_eq!(format!("{:x}", Sha256::digest(&raw)), f[6]);
        assert_eq!(raw.len(), 8*n);
        let keys: Vec<u64> = raw.chunks_exact(8)
            .map(|b| u64::from_le_bytes(b.try_into().unwrap())).collect();
        for (order, method) in f[8].split('|').enumerate() {
            let func: Counter = match method {
                "anchor-mask" => anchor_mask_counter::count,
                "phase-window" => phase_window_counter::count,
                "anchor-scalar" => scalar,
                "anchor-difference" => projected::count,
                "endpoint-sweep" => controls::EVENTS,
                "dense-difference" => controls::DENSE,
                "bitset" => controls::BITSET,
                "direct" => controls::DIRECT,
                _ => panic!("unknown method {method}"),
            };
            let key = (f[0].to_owned(), n, method.to_owned());
            let mut chunk = if rep == 0 { 1 } else { batches[&key] };
            let (mut result, mut elapsed, mut calls) = (0, 0u128, 0u128);
            loop {
                let start = Instant::now();
                for _ in 0..chunk {
                    result = black_box(func)(black_box(&keys), w, c);
                    assert_eq!(result, expected, "{key:?}");
                }
                elapsed += start.elapsed().as_nanos().max(1);
                calls += chunk;
                if rep == 0 || elapsed >= 250_000 || calls == 4096 { break; }
                chunk = ((500_000-elapsed)*calls).div_ceil(elapsed).min(4096-calls);
            }
            if rep == 0 {
                batches.insert(key, 500_000u128.div_ceil(elapsed).min(4096));
            }
            writeln!(out, "Rust,{},{n},{w},{c},{rep},{method},{order},{elapsed},{calls},{result}", f[0]).unwrap();
        }
        out.flush().unwrap();
    }
}
