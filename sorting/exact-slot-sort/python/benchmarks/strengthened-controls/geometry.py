"""Independent occupancy-based route expectations for four new controls."""
from array import array
import csv,math,sys
from functools import reduce
from pathlib import Path
D=Path(__file__).resolve().parent
files={}
for r in csv.DictReader((D/'fixture-records.csv').open()):files[r['path']]=r
with (D/'geometry.csv').open('w',newline='') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow(('panel','family','n','seed','sha256','span','distinct','gcd','bitmap_64n_eligible','histogram_16n_eligible','exact_progression','gcd_bitmap_eligible'))
 for name,r in sorted(files.items()):
  x=array('Q');x.frombytes((D/'build/fixtures'/name).read_bytes())
  if sys.byteorder!='little':x.byteswap()
  n=len(x);lo=min(x);span=max(x)-lo;k=len(set(x));g=reduce(math.gcd,(v-lo for v in x),0)
  ap=span==0 or (k==n and span%(n-1)==0 and g==span//(n-1))
  w.writerow((r['panel'],r['original_family'],n,r['seed'],r['sha256'],span,k,g,int(k==n and span<64*n),int(span<16*n),int(ap),int(k==n and g!=0 and span//g<64*n)))
