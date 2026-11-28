use std::{env, fs::File, io::{self, BufReader, BufWriter, Read, Write}};

fn bytes<const N: usize>(input: &mut impl Read) -> io::Result<[u8; N]> {
    let mut b = [0; N];
    input.read_exact(&mut b)?;
    Ok(b)
}

fn main() -> io::Result<()> {
    let mut input = BufReader::new(File::open(env::args().nth(1).expect("fixture path"))?);
    let mut out = BufWriter::new(io::stdout().lock());
    for _ in 0..u32::from_be_bytes(bytes(&mut input)?) {
        let w = u64::from_be_bytes(bytes(&mut input)?);
        let cap = u32::from_be_bytes(bytes(&mut input)?) as usize;
        let n = u32::from_be_bytes(bytes(&mut input)?) as usize;
        let mut keys = Vec::with_capacity(n);
        for _ in 0..n {
            keys.push(u64::from_be_bytes(bytes(&mut input)?));
        }
        out.write_all(&phase_window_counter::count(&keys, w, cap).to_be_bytes())?;
        out.write_all(&anchor_mask_counter::count(&keys, w, cap).to_be_bytes())?;
    }
    assert_eq!(input.read(&mut [0u8; 1])?, 0);
    out.flush()
}
