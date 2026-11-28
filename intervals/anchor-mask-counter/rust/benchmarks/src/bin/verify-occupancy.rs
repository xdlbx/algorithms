// Independent validation by updating actual bin occupancies as the phase advances.
use sha2::{Digest, Sha256};
use std::io::{BufWriter, Write};
use std::{env, fs, path::Path};

mod reference {
    #![allow(dead_code)]
    include!("../../../../../phase-window-counter/rust/src/bin/bench.rs");
    pub fn check(keys: &[u64], width: u64, cap: usize) -> u64 {
        occupancy(keys, width, cap)
    }
}

fn main() {
    let args: Vec<_> = env::args().collect();
    let dir = Path::new(&args[1]);
    let mut out = BufWriter::new(fs::File::create(&args[2]).unwrap());
    writeln!(out, "family,n,w,c,rep,sha256,expected,actual").unwrap();
    for record in fs::read_to_string(dir.join("schedule.csv")).unwrap().lines().skip(1) {
        let f: Vec<_> = record.split(',').collect();
        let n: usize = f[1].parse().unwrap();
        let w: u64 = f[2].parse().unwrap();
        let c: usize = f[3].parse().unwrap();
        let expected: u64 = f[7].parse().unwrap();
        let raw = fs::read(dir.join(f[5])).unwrap();
        assert_eq!(format!("{:x}", Sha256::digest(&raw)), f[6]);
        assert_eq!(raw.len(), 8*n);
        let xs: Vec<u64> = raw.chunks_exact(8)
            .map(|b| u64::from_le_bytes(b.try_into().unwrap())).collect();
        let result = reference::check(&xs, w, c);
        assert_eq!(result, expected, "{}", f[5]);
        writeln!(out, "{},{n},{w},{c},{},{},{expected},{result}", f[0],f[4],f[6]).unwrap();
    }
}
