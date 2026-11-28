"""Profile the already checker-validated sorted values without repeating a sorting algorithm."""
import csv
from pathlib import Path
import numpy as np

D=Path(__file__).resolve().parents[1]
def main():
    with (D/'results/fixtures.csv').open() as f: rows=list(csv.DictReader(f))
    with (D/'results/input-profiles.csv').open('w',newline='') as f:
        out=csv.writer(f,lineterminator='\n');out.writerow(('family','n','min_key','max_key','distinct','repeated_positions'))
        for r in rows:
            n=int(r['n']);family=r['generator'];a=np.memmap(D/'data'/f'{family}-{n}.sorted.u64le',dtype='<u8',mode='r')
            assert len(a)==n
            distinct=1+sum(int(np.count_nonzero(a[i:min(i+250000,n)] != a[i-1:min(i+250000,n)-1])) for i in range(1,n,250000))
            out.writerow((family,n,int(a[0]),int(a[-1]),distinct,n-distinct))
if __name__=='__main__':main()
