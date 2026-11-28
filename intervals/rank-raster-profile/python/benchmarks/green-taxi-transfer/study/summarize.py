"""Independently verify every raw answer, candidate/fastest date pair and rejection."""
import argparse,csv,hashlib,json
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import median
def rows(p):
 with p.open() as f:return list(csv.DictReader(f))
def table(p,header,body):
 with p.open('w',newline='') as f:
  wr=csv.writer(f,lineterminator='\n');wr.writerow(header.split(','));wr.writerows(body)
def main():
 p=argparse.ArgumentParser();p.add_argument('corpus',type=Path);p.add_argument('out',type=Path);p.add_argument('--yellow',action='store_true');a=p.parse_args()
 n=32768 if a.yellow else 4096
 arms=('discovery','confirmation') if a.yellow else ('march','september')
 family='taxi' if a.yellow else 'green-taxi'
 m={ (r['id'],r['w']):r for r in rows(a.corpus/'manifest.csv')};truth={(r['id'],r['w']):r['profile'] for r in rows(a.corpus/'answers.csv')}
 assert truth.keys()==m.keys()
 vals=defaultdict(list)
 for r in ([] if a.yellow else rows(a.corpus/'phase-peaks.csv')):
  vals[r['id'],r['w']].append((int(r['phase']),int(r['peak'])))
 for k,v in vals.items():
  assert [p for p,_ in v]==list(range(int(k[1])))
  assert '|'.join(f'{b}:{c}' for b,c in sorted(Counter(h for _,h in v).items()))==truth[k]
 for k,r in m.items():
  raw=(a.corpus/r['path']).read_bytes()
  assert len(raw)==8*n and hashlib.sha256(raw).hexdigest()==r['sha256']
 roles=json.loads((a.out/'roles.json').read_text());paired=[];grouped=[];date_rows=[];totals=[]
 for lang,w in [('cpp','300'),('rust','60')]:
  if lang not in roles:continue
  candidate=next(x for x,y in roles[lang].items() if y=='candidate')
  data=defaultdict(dict);calls=total=0
  for worker in ('A','B'):
   for arm in arms:
    prefix=a.out/f'{worker}-{lang}-{arm}'
    schedule=rows(prefix.with_name(prefix.name+'-schedule.csv'));required={}
    for r in schedule:
     methods=r['methods'].split('|');assert len(set(methods))==len(roles[lang])==len(methods) and set(methods)==set(roles[lang])
     assert r['w']==w and r['expected']==truth[(r['id'],w)] and r['stage']==arm and r['path']==m[(r['id'],w)]['path']
     for x in methods:required[r['id'],x]=r
    for r in rows(prefix.with_suffix('.csv')):
     s=required.pop((r['id'],r['method']));assert s['w']==w==r['w'] and s['expected']==r['profile'] and r['n']==str(n)
     assert r['stage']==arm and (r['family'] if lang=='cpp' else r['source'])==family
     if lang=='rust':assert r['sha256']==m[r['id'],w]['sha256'] and r['worker']==worker and r['verified']=='yes'
     c,t=int(r['calls']),int(r['elapsed_ns']);assert c>=5 and t>=5_000_000;calls+=c;total+=1
     data[(arm,worker,r['id'])][r['method']]=Fraction(t,c)
    assert not required
  totals.append((lang,w,len(roles[lang]),sum(r=='independent' for r in roles[lang].values()),total,calls))
  for panel in ['independent','all-including-siblings']:
   by_arm=defaultdict(list);by_date=defaultdict(list)
   for (arm,worker,id),v in sorted(data.items()):
    opt=[m for m,role in roles[lang].items() if role=='independent' or (m!=candidate and panel=='all-including-siblings')]
    best=min(opt,key=lambda m:(v[m],m));r=v[candidate]/v[best]
    paired.append((lang,w,panel,arm,worker,id,candidate,best,float(v[candidate]/1000),float(v[best]/1000),float(r),int(r<1)))
    by_arm[arm,worker].append((r,v[candidate],v[best],best));by_date[arm,id].append((worker,r,v[candidate],v[best],best))
   sub=[]
   for (arm,worker),xs in sorted(by_arm.items()):
    r=[z[0] for z in xs];md=median(r);wins=sum(t<1 for t in r)
    leaders=Counter(z[3] for z in xs)
    sub.append((lang,w,panel,arm,worker,len(r),wins,float(md),float(median(z[1] for z in xs)/1000),float(median(z[2] for z in xs)/1000),'|'.join(f'{k}:{v}' for k,v in sorted(leaders.items())),int(len(r)==8 and wins==8 and md<=Fraction(9,10))))
   grouped.extend([(*q,int(all(z[-1] for z in sub) and len(sub)==4)) for q in sub])
   for (arm,id),zs in sorted(by_date.items()):
    zs=sorted(zs);assert [q[0] for q in zs]==['A','B']
    date_rows.append((lang,w,panel,arm,id,median(float(z[2]/1000) for z in zs),median(float(z[3]/1000) for z in zs),float(median(z[1] for z in zs)),zs[0][4],zs[1][4],sum(z[1]<1 for z in zs)))
 table(a.out/'paired.csv','language,w,panel,month,worker,date,candidate,fastest_control,candidate_us,fastest_us,candidate_over_fastest,win',paired)
 table(a.out/'summary.csv','language,w,panel,month,worker,dates,wins,median_paired_ratio,median_candidate_us,median_fastest_us,leading_methods,passed_group,all_groups_passed',grouped)
 table(a.out/'date-medians.csv','language,w,panel,month,date,median_worker_candidate_us,median_worker_fastest_us,median_worker_paired_ratio,fastest_method_A,fastest_method_B,worker_wins',date_rows)
 table(a.out/'checks.csv','language,w,methods,independent_controls,observations,verified_timed_calls',totals)
 print('All full profiles, query/fixture digests and method schedules verified:',totals)
 for lang in roles:
  for panel in ['independent','all-including-siblings']:
   x=[v for v in grouped if v[0]==lang and v[2]==panel]
   print(lang,panel,'wins',sum(z[6] for z in x),'of',sum(z[5] for z in x),'arm ratios',[round(z[7],4) for z in x])
if __name__=='__main__':main()
