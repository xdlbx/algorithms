use std::fs::File;
use std::io::{BufRead, BufReader, Read};
type Sort = fn(&mut [u64]) -> &'static str;

fn vector(input: &mut impl Read, n: usize) -> Vec<u64> {
    let mut bytes=vec![0;8*n];
    input.read_exact(&mut bytes).unwrap();
    bytes.chunks_exact(8).map(|a| u64::from_le_bytes(a.try_into().unwrap())).collect()
}
fn main() {
    let methods: [Sort;5]=[exact_slot_sort::sort,one_spill_sort::sort,twin_bucket_sort::sort,
                           any_spacing_pair_sort::sort,mean_width_pair_sort::sort];
    let labels=["trivial","placed","range_fallback","collision_fallback","repaired","pairs"];
    let mut f=BufReader::new(File::open(std::env::args().nth(1).expect("corpus")).unwrap());
    let mut magic=[0u8;8];
    f.read_exact(&mut magic).unwrap();
    assert_eq!(&magic,b"SRTQA001");
    for ordinal in 0.. {
        if f.fill_buf().unwrap().is_empty() { break; }
        let mut header=[0u8;9];
        f.read_exact(&mut header).unwrap();
        let n=u32::from_le_bytes(header[..4].try_into().unwrap()) as usize;
        let keys=vector(&mut f,n);
        let expected=vector(&mut f,n);
        let mut result=ordinal.to_string();
        for (j,sort) in methods.iter().enumerate() {
            let mut data=keys.clone();
            let route=sort(&mut data);
            assert!(data==expected && route==labels[header[4+j] as usize], "case {ordinal}, method {j}, route {route}");
            result.push(',');result.push_str(route);
        }
        println!("{result}");
    }
}
