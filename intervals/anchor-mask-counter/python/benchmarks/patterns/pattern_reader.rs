use std::{env, fs, io::{self, Write}};
use anchor_mask_counter::count;
fn main() {
    let bytes = fs::read(env::args().nth(1).expect("fixture file")).unwrap();
    let mut cursor = bytes.as_slice();
    let mut answers = Vec::new();
    while !cursor.is_empty() {
        let width = u64::from_be_bytes(cursor[..8].try_into().unwrap());
        let n = u32::from_be_bytes(cursor[8..12].try_into().unwrap()) as usize;
        let keys: Vec<u64> = cursor[12..12+8*n].chunks_exact(8)
            .map(|word| u64::from_be_bytes(word.try_into().unwrap())).collect();
        let answer = count(&keys, width, 1);
        assert!(answer <= 64);
        answers.push(answer as u8);
        cursor = &cursor[12+8*n..];
    }
    io::stdout().write_all(&answers).unwrap();
}
