"""Draw the real-timestamp subset. Each individual ratio uses that input's fastest control."""
from collections import defaultdict
import csv,statistics
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

root=Path(__file__).resolve().parent
def read(path):
    with path.open() as f:return list(csv.DictReader(f))
def panel(datafile,candidate,phase,language):
    inputs=defaultdict(dict)
    for r in read(root/datafile):
        if r['family']=='trace_seconds' and int(r['rep']):
            inputs[int(r['n']),int(r['rep'])][r['method']]=int(r['elapsed_ns'])
    sizes=defaultdict(list)
    for (n,rep),methods in sorted(inputs.items()):
        time=methods.pop(candidate); winner=min(methods,key=lambda k:(methods[k],k));sizes[n].append(methods[winner]/time)
    return [dict(panel=phase,language=language,n=n,reps=len(xs),median_ratio=statistics.median(xs),
                 faster_repeats=sum(x>1 for x in xs),min_ratio=min(xs),max_ratio=max(xs)) for n,xs in sorted(sizes.items())]
rows=[]
for tag,language,candidate,file in [('swift','Swift','mean-width-pair-sort','swift-timings.csv'),
('javascript','JavaScript','number-lane-mean-width','javascript-lane-timings.csv')]:
    rows+=panel(file,candidate,'Screen',language)+panel('heldout-'+tag+'.csv',candidate,'Holdout',language)
with (root/'qualification-data.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
fig,ax=plt.subplots(figsize=(8.2,4.55))
fig.subplots_adjust(left=.21,right=.95,bottom=.23,top=.79)
fig.text(.035,.95,'Shuffled real timestamps on Swift and JavaScript',fontsize=16,weight='bold',color='#17354a')
fig.text(.035,.88,'Median of fastest-control time / candidate time on each input. Higher favors Mean-Width.',fontsize=10,color='#394954')
ys={('Swift',4096):3,('Swift',65536):2,('JavaScript',4096):1,('JavaScript',65536):0}
colors={'Screen':'#637987','Holdout':'#006e65'}
for k,y in ys.items():
    sub=[r for r in rows if (r['language'],r['n'])==k]
    a,b=sub
    ax.plot([a['median_ratio'],b['median_ratio']],[y+.12,y-.12],color='#bec8ce',lw=2)
    for r in sub:
        dy=.12 if r['panel']=='Screen' else -.12
        x=r['median_ratio']
        ax.plot(x,y+dy,'o' if dy>0 else 's',markersize=7,color=colors[r['panel']])
        ax.annotate(f"{x:.2f}×  ({r['faster_repeats']}/{r['reps']})",(x,y+dy),xytext=(8,3 if dy>0 else -9),textcoords='offset points',fontsize=9,color=colors[r['panel']])
ax.axvline(1,color='#303e44',ls='--',lw=1)
ax.set_xlim(.3,2.4);ax.set_ylim(-.4,3.55)
ax.set_yticks(list(ys.values()),[f'{l}  {n:,}' for l,n in ys])

ax.grid(axis='x',color='#e0e7ea',lw=.7)
for s in ('top','right','left'):ax.spines[s].set_visible(False)
ax.tick_params(axis='y',length=0)
fig.legend([Line2D([],[],marker='o',ls='',color=colors['Screen']),Line2D([],[],marker='s',ls='',color=colors['Holdout'])],
           ['Screen: native, radix and bounded counting','Holdout: adds grid siblings, histogram and verified progression'],
           loc='lower left',bbox_to_anchor=(.022,.016),fontsize=9,frameon=False)
fig.text(.035,.146,'Parentheses count faster repeats. Release requires ≥1.111× in both panels and a win on every holdout repeat.',fontsize=9,color='#394954')
fig.savefig(root/'qualification.png',dpi=185,facecolor='white');plt.close(fig)
