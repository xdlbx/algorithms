// A separate Cargo application depends on the installed release crate.
use std::io::{self, Read};

fn main() {
    println!("{}", match std::env::consts::ARCH {
        "aarch64" => "ARM64", "x86_64" => "X64", _ => panic!("unexpected target")
    });
    let mut text = String::new();
    io::stdin().read_to_string(&mut text).unwrap();
    let mut words = text.split_whitespace();
    while let Some(raw_width) = words.next() {
        let width = raw_width.parse().unwrap();
        let n: usize = words.next().unwrap().parse().unwrap();
        let xs: Vec<u64> = (0..n).map(|_| words.next().unwrap().parse().unwrap()).collect();
        for (peak, count) in rank_raster_profile::profile(&xs, width) {
            print!("{peak}={count} ");
        }
        println!();
    }
}
