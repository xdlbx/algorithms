"""Generate official textual fixtures, run PBBS drivers and checker, then pack exact results."""
from array import array
import csv
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys

D=Path(__file__).resolve().parents[1]
def digest(path):
    h=sha256()
    with path.open('rb') as f:
        while data:=f.read(1048576):h.update(data)
    return h.hexdigest()

def pack(src,dst,n):
    seen=0
    with src.open() as inp,dst.open('wb') as out:
        assert inp.readline().rstrip()=='sequenceInt'
        while True:
            lines=inp.readlines(1024*1024)
            if not lines:break
            block=array('Q',map(int,lines))
            if sys.byteorder!='little':block.byteswap()
            block.tofile(out);seen+=len(block)
    if seen!=n:raise ValueError((src,seen,n))

def main():
    lock=Path(sys.argv[1]);rows=[]
    for n in (10**6,10**7):
        for dist in ('randomSeq','exptSeq'):
            stem=f'{dist}-{n}';src=D/'data'/(stem+'.txt');out=D/'data'/(stem+'.sorted.txt')
            base=dict(os.environ,PARLAY_NUM_THREADS='1')
            subprocess.run([D/'bin'/dist,'-t','int',str(n),src],env=base,check=True)
            logs=[]
            for method,workers in [('serialRadixSort',1),('parallelRadixSort',1),('parallelRadixSort',4)]:
                env=dict(base,PARLAY_NUM_THREADS=str(workers))
                log=D/'results'/f'{stem}-{method}-w{workers}.log'
                with log.open('w') as f:
                    subprocess.run([sys.executable,lock,D/'bin'/method,'-r','3','-b',str((n-1).bit_length()),'-o',out,src],check=True,env=env,stdout=f,stderr=subprocess.STDOUT)
                subprocess.run([sys.executable,lock,D/'bin/isortCheck',src,out],check=True,env=base)
                logs.append(digest(out))
            assert len(set(logs))==1
            binary=D/'data'/(stem+'.u64le');oracle=D/'data'/(stem+'.sorted.u64le')
            pack(src,binary,n);pack(out,oracle,n)
            rows.append((dist,n,digest(src),digest(binary),digest(out),digest(oracle)))
            with (D/'results/fixtures.csv').open('w',newline='') as f:
                w=csv.writer(f);w.writerow(('generator','n','pbbs_input_sha256','u64le_input_sha256','pbbs_output_sha256','u64le_output_sha256'));w.writerows(rows)
            print(stem,'native reference and official checker passed',flush=True)
if __name__=='__main__': main()
