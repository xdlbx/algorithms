use std::{env,fs,time::Instant};
fn read(p:&str,n:usize)->Vec<u64> {
  let bytes=fs::read(p).expect("fixture"); assert_eq!(bytes.len(),8*n);
  bytes.chunks_exact(8).map(|b|u64::from_le_bytes(b.try_into().unwrap())).collect()
}
fn histogram(a:&mut [u64])-> &'static str {
  let mut bins=vec![0u32;a.len()];
  for &v in a.iter(){bins[v as usize]+=1;}
  let mut p=0;
  for (v,n) in bins.into_iter().enumerate(){let end=p+n as usize;a[p..end].fill(v as u64);p=end;}
  "known-range"
}
fn main(){
 let args:Vec<String>=env::args().collect();let n:usize=args[4].parse().unwrap();let reps:usize=args[5].parse().unwrap();
 let src=read(&args[1],n);let refvals=read(&args[2],n);
 let mut methods:[(&str,fn(&mut [u64])->&'static str);8]=[
  ("exact-slot-sort",exact_slot_sort::sort),("one-spill-sort",one_spill_sort::sort),("twin-bucket-sort",twin_bucket_sort::sort),
  ("any-spacing-pair-sort",any_spacing_pair_sort::sort),("mean-width-pair-sort",mean_width_pair_sort::sort),
  ("slice-unstable",|a|{a.sort_unstable();"builtin"}),("slice-stable",|a|{a.sort();"builtin"}),("bounded-counting",histogram)];
 let mut s=20261128u64;
 for rep in 0..=reps{
  for i in (1..methods.len()).rev(){s^=s<<13;s^=s>>7;s^=s<<17;methods.swap(i,s as usize%(i+1));}
  for (i,(name,run)) in methods.iter().enumerate(){
   let mut a=src.clone();let t=Instant::now();let route=run(&mut a);let elapsed=t.elapsed().as_nanos();
   assert_eq!(a,refvals,"{name}");println!("rust,{},{n},{rep},{i},{name},{route},{elapsed},yes",args[3]);
  }
 }
}
