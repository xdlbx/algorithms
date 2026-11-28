"""Generate large independent cases and separate Python integer sorted references."""
from array import array
import csv,hashlib,random,sys
from pathlib import Path
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
n=1_048_576;mask=2**64-1
def write(a,file):
    a=array('Q',a);assert a.itemsize==8
    if sys.byteorder!='little':a.byteswap()
    raw=a.tobytes();(out/file).write_bytes(raw);return hashlib.sha256(raw).hexdigest()
with (out/'manifest.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(['family','n','input','expected','input_sha256','expected_sha256'])
    for name in ['sorted','reverse','all_duplicates','many_duplicates','wide_random','shuffled_unique','near_uint64_max','cross_sign_bit']:
        seed=int.from_bytes(hashlib.sha256(('research-languages-million-v1/'+name).encode()).digest(),'big')
        r=random.Random(seed)
        if name=='sorted':a=[7*i for i in range(n)]
        elif name=='reverse':a=[7*i for i in range(n-1,-1,-1)]
        elif name=='all_duplicates':a=[mask]*n
        elif name=='many_duplicates':a=[mask-r.randrange(1024) for _ in range(n)]
        elif name=='wide_random':a=[r.getrandbits(64) for _ in range(n)]
        elif name=='shuffled_unique':a=[(i*0x9e3779b97f4a7c15)&mask for i in range(n)];r.shuffle(a)
        elif name=='near_uint64_max':a=[mask-i*3 for i in range(n)];r.shuffle(a)
        elif name=='cross_sign_bit':a=[(1<<63)-n//2+i for i in range(n)];r.shuffle(a)
        ip=name+'.u64le';expected=name+'-sorted.u64le'
        w.writerow((name,n,ip,expected,write(a,ip),write(sorted(a),expected)))
