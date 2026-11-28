"""Prepare independent source-group schedules and execute complete profile comparisons."""
import argparse,csv,fcntl,hashlib,os,random,struct,subprocess,sys
from collections import Counter,defaultdict
from pathlib import Path
D=Path(__file__).resolve().parent
J=Path(os.getenv('JAVA_HOME',str(D.parents[1]/'langtools/jdk/Contents/Home')))
METHODS=['rank-hit','aligned-prune','unpruned','component-prune','threshold-windows','event-sweep','static-hist','sliding-envelope','certified-profile','direct']
COLUMNS='family,stage,id,n,w,rep,path,profile,methods'.split(',')
CORPUS=D.parent/'corpus/fixtures'
def read(p):
    with p.open() as f:return list(csv.DictReader(f))
def write(p,rows):
    with p.open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=COLUMNS,lineterminator='\n');out.writeheader();out.writerows(rows)
def hash_(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def oracle(x,w):
    bins=Counter(v//w for v in x); freq=Counter(bins.values());events=defaultdict(list)
    for v in x:
        b,r=divmod(v,w)
        if r+1<w:events[r+1].append(b)
    peak=max(freq,default=0);hist=Counter();old=0
    for p,grp in sorted(events.items()):
        hist[peak]+=p-old
        for b in grp:
            freq[bins[b]]-=1;bins[b]-=1;freq[bins[b]]+=1
            freq[bins[b-1]]-=1;bins[b-1]+=1;freq[bins[b-1]]+=1
            peak=max(peak,bins[b-1])
        while peak and freq[peak]==0:peak-=1
        old=p
    hist[peak]+=w-old
    assert sum(hist.values())==w
    return '|'.join(f'{k}:{v}' for k,v in sorted(hist.items()) if v)
def synthetic(f,n,w,seed):
    r=random.Random(seed);start=(1<<63)*r.randrange(2)+r.randrange(100000)
    if f=='coincident':return [start]*n
    if f=='separated':gaps=[r.randrange(w,5*w) for _ in range(n)]
    elif f=='flat':gaps=[r.randrange(0,max(3,w//8)) for _ in range(n)]
    elif f=='jitterwarm':gaps=[r.randrange(0,max(3,w//12)) for _ in range(n)]
    else:
        gaps=[r.randrange(w,4*w) for _ in range(n)]
        bursts=[(n//2,max(12,n//16))] if f=='center-burst' else ([(int(n*.137),max(5,n//128))] if f=='offset-burst' else [(n//3,max(10,n//20)),(n*3//4,max(9,n//22))])
        for mid,size in bursts:
            lo=mid-size//2
            rr=sorted(r.randrange(w) for _ in range(size));gaps[lo+1:lo+size]=[b-a for a,b in zip(rr,rr[1:])]
    a=[]
    for gap in gaps:start+=gap;a.append(start)
    return a
def prepare():
    raw=D/'synthetic';raw.mkdir(exist_ok=True)
    assert hash_(CORPUS/'answers.csv')=='d36f791de078ae11923af6db29c542c5139ae0232044e1f23d6dd20b75bc57ed'
    assert hash_(CORPUS/'manifest.csv')=='0e801cb606e4ce36c645a7ef94a7e9c987c3c14411aaa0db9a9d8197d536a4b7'
    def ident(v):return tuple(v[k] for k in ('source','stage','id','n','w'))
    refs={ident(r):r['profile'] for r in read(CORPUS/'answers.csv')}
    base=defaultdict(list);ranks=defaultdict(dict);inputs=[]
    for v in read(CORPUS/'manifest.csv'):
        source,stage,id,n,w=ident(v);n,w=int(n),int(w);p=CORPUS/v['path'];assert hash_(p)==v['sha256']
        rank=ranks[source,stage];rep=rank.setdefault(id,len(rank)+1)
        base[stage].append(dict(family=source,stage=stage,id=id,n=n,w=w,rep=rep,path=str(p),profile=refs[ident(v)]))
        inputs.append((str(p),v['sha256']))
    def add(stage,f,n,w,rep,seed):
        p=raw/f'{stage}-{f}-{n}-{w}-{rep}.u64le';xs=synthetic(f,n,w,seed)
        p.write_bytes(struct.pack(f'<{n}Q',*xs));inputs.append((str(p),hash_(p)))
        base[stage].append(dict(family=f,stage=stage,id=f'seed{rep}',n=n,w=w,rep=rep,path=str(p),profile=oracle(xs,w)))
    for stage in ('discovery','confirmation'):
        for n in (512,8192):
            for f in ('flat','coincident','separated','center-burst','offset-burst','two-bursts'):
                for rep in range(7):add(stage,f,n,257,rep,f'ppp/f2c911ba/{stage}/{n}/{f}/{rep}')
    for n,w in [(512,257),(8192,257),(2048,60),(2048,300),(2048,900),(2048,1000000),(2048,5000000),(2048,60000000)]:
        for f in ('jitterwarm','center-burst','two-bursts','separated'):
            add('warm',f,n,w,1,f'ppp/warm/019d/{n}/{w}/{f}')
    schedules=D/'schedules';schedules.mkdir(exist_ok=True)
    for worker in ('A','B'):
        for arm,old in base.items():
            rows=[]
            for rep in sorted({r['rep'] for r in old}):
                block=[r.copy() for r in old if r['rep']==rep]
                for r in block:
                    names=[m for m in METHODS if m!='direct' or r['n']*r['w']<=12000000]
                    random.Random(f'peak/order/723f/{worker}/{arm}/{r["id"]}/{r["family"]}/{r["n"]}/{r["w"]}').shuffle(names);r['methods']='|'.join(names)
                random.Random(f'peak/blocks/923a/{worker}/{arm}/{rep}').shuffle(block);rows.extend(block)
            write(schedules/f'{worker}-{arm}.csv',rows)
    with (schedules/'input-hashes.csv').open('w',newline='') as f:
        wr=csv.writer(f,lineterminator='\n');wr.writerow(['path','sha256']);wr.writerows(sorted(set(inputs)))
def run():
    lock=D.parent/'timing.lock';s=D/'schedules';out=D/'results';out.mkdir(exist_ok=True)
    for r in read(s/'input-hashes.csv'):assert hash_(Path(r['path']))==r['sha256']
    for worker in ('A','B'):
        for lang in ('cpp','java'):
            for arm in ('discovery','confirmation'):
                schedule=s/f'{worker}-{arm}.csv';target=out/f'{worker}-{lang}-{arm}.csv'
                command=[D/'build/bench',schedule,target] if lang=='cpp' else [J/'bin/java','-Xms512m','-Xmx512m','-cp',D/'build/classes','Bench',s/f'{worker}-warm.csv',schedule,target]
                with lock.open('a') as handle:
                    fcntl.flock(handle,fcntl.LOCK_EX);subprocess.run(command,check=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('step',choices=('prepare','run'));a=p.parse_args();(prepare if a.step=='prepare' else run)()
