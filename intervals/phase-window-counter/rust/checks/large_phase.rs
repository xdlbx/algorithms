use std::env;
use std::fs;
use phase_window_counter::count;

fn main() {
    let args: Vec<_> = env::args().collect();
    let bytes = fs::read(&args[1]).unwrap();
    let keys: Vec<u64> = bytes.chunks_exact(8)
        .map(|word| u64::from_le_bytes(word.try_into().unwrap()))
        .collect();
    let width = args[2].parse().unwrap();
    let capacity = args[3].parse().unwrap();
    println!("{}", count(&keys, width, capacity));
}
