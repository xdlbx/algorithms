"""Independent disjoint UCI samples and randomly generated structural/negative controls."""
import csv,hashlib,random,struct,sys
from datetime import datetime,timedelta
from decimal import Decimal
from pathlib import Path
from zipfile import ZipFile

source, dest = map(Path,sys.argv[1:])
assert hashlib.sha256(source.read_bytes()).hexdigest()=='9f84b46ade8a2d8e1286ec4b2b6c2987a45a755c59f263be3b3b3d10dfbda3ff'
dest.mkdir(parents=True,exist_ok=True)
def rng(*parts):
    return random.Random(int.from_bytes(hashlib.sha256('/'.join(map(str,('language-port-confirmation-v1',*parts))).encode()).digest(),'big'))
windows={}
for block,n in enumerate([4096,65536]):
 for rep in range(10):
    # 70,000 observed rows separate windows; sizes also use disjoint regions.
    windows[100000+block*750000+rep*70000]=(n,rep)
seconds={}; volts={}
with ZipFile(source) as z, z.open('household_power_consumption.txt') as rows:
    head=next(rows).decode().strip().split(';'); voltage=head.index('Voltage')
    active=None
    for i,row in enumerate(rows,1):
        if i in windows:
            active=windows[i];seconds[active]=[];volts[active]=[]
        if active is None:continue
        n,_=active
        fields=row.decode().split(';')
        if len(seconds[active])<n:
            stamp=datetime.strptime(' '.join(fields[:2]),'%d/%m/%Y %H:%M:%S')
            seconds[active].append((stamp-datetime(1970,1,1))//timedelta(seconds=1))
        if len(volts[active])<n and fields[voltage] not in {'','?'}:
            volts[active].append(int(100*Decimal(fields[voltage])))
        if len(volts[active])==n and len(seconds[active])==n:active=None
        if len(volts)==20 and active is None:break
families=('trace_seconds','trace_voltage','uniform64','aligned_jitter','half_shift','nondyadic_triple')
base=0x82ac000000000000
entries=[]
for n in (4096,65536):
 for rep in range(10):
  for family in families:
    r=rng('values',family,n,rep)
    if family=='trace_seconds': a=seconds[n,rep].copy()
    elif family=='trace_voltage': a=volts[n,rep].copy()
    elif family=='uniform64': a=[r.getrandbits(64) for _ in range(n)]
    else:
        step=5 if family=='nondyadic_triple' else 65536
        origin=(base//40*40+5 if step==5 else base+(32768 if family=='half_shift' else 0))
        a=[origin+i*step+r.randrange(step) for i in range(n)]
        if step==5:a[:3]=[origin+3,origin+5,origin+10]
    assert len(a)==n
    r.shuffle(a)
    raw=struct.pack(f'<{n}Q',*a);file=f'{family}-{n}-{rep}.u64le';(dest/file).write_bytes(raw)
    entries.append((family,n,rep,file,hashlib.sha256(raw).hexdigest()))
methods=['mean-width-pair-sort','native','byte-radix','count-or-native','exact-slot','one-spill','twin-bucket','any-spacing','fitted-histogram','verified-progression']
for lang in ['swift','javascript']:
 with (dest/(lang+'-schedule.csv')).open('w',newline='') as out:
    w=csv.writer(out,lineterminator='\n');w.writerow(('family','n','rep','path','sha256','methods'))
    for rep in range(10):
        ss=[e for e in entries if e[2]==rep];rng('caseorder',rep).shuffle(ss)
        for e in ss:
            m=methods+(['number-lane-mean-width'] if lang=='javascript' else [])
            rng('methods',lang,*e[:3]).shuffle(m)
            w.writerow((*e,'|'.join(m)))
