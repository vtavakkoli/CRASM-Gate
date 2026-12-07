from pathlib import Path
from analysis import load
import numpy as np

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "figures"
OUT.mkdir(exist_ok=True)
rows = load("directions.csv")
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
ids=np.arange(1,7)
errors=np.array([[int(r['n'])-int(r['det_correct']),int(r['n'])-int(r['assisted_correct']),int(r['n'])-sum(int(r['model_'+t]) for t in ('easy','medium','hard'))] for r in rows])
times=np.array([[float(r[k]) for k in ('det_seconds','assisted_seconds','model_seconds')] for r in rows])
cm=LinearSegmentedColormap.from_list('ink',['#f0f3f5','#16465d'])
fig, (a,b)=plt.subplots(1,2,figsize=(4.65,2.4),gridspec_kw={'width_ratios':[1,1.25]})
a.imshow(errors,cmap=cm,vmin=0,vmax=160,aspect='auto')
a.set(xticks=range(3),xticklabels=['D','G','L'],yticks=range(6),yticklabels=ids);a.set_ylabel('Direction');a.set_title('A  Errors',loc='left',fontweight='bold',fontsize=10)
for i in range(6):
 for j in range(3):a.text(j,i,str(errors[i,j]),ha='center',va='center',color='white' if errors[i,j]>75 else '#142e3d',fontsize=9)
a.set_xticks(np.arange(-.5,3,1),minor=True);a.set_yticks(np.arange(-.5,6,1),minor=True);a.grid(which='minor',color='white',linewidth=1);a.tick_params(which='both',length=0)
for sp in a.spines.values():sp.set_visible(False)
for j,(marker,col,name,off) in enumerate(zip(['o','D','^'],['#173b4c','#087b78','#b15428'],['D','G','L'],[-.13,0,.13])):b.scatter(times[:,j],np.arange(6)+off,s=24,marker=marker,color=col,label=name,zorder=3)
b.set_xscale('log');b.set_xlim(.025,55);b.set_ylim(5.5,-.5);b.set_yticks(range(6),[]);b.set_xticks([.03,.1,1,10,40],['.03','.1','1','10','40']);b.tick_params(axis='both',length=0,labelsize=8);b.grid(True,which='major',alpha=.3);b.set_xlabel('Seconds / case');b.set_title('B  Mean time',loc='left',fontweight='bold',fontsize=10);b.legend(loc='upper center',bbox_to_anchor=(.5,-.22),ncol=3,frameon=False,fontsize=8,handletextpad=.1,columnspacing=.5)
fig.subplots_adjust(left=.11,right=.98,top=.88,bottom=.29,wspace=.16)
fig.savefig(OUT / 'directional_results.pdf');plt.close(fig)
counts=np.array([[int(r['model_'+t]) for t in ('easy','medium','hard')] for r in rows])
fig,a=plt.subplots(figsize=(2.47,2.4));a.imshow(counts,cmap=cm,vmin=0,vmax=80,aspect='auto');a.set(xticks=range(3),xticklabels=['E','M','H'],yticks=range(6),yticklabels=ids);a.xaxis.tick_top();a.set_ylabel('Direction');a.set_title('Correct choices',loc='left',fontweight='bold',fontsize=10,pad=8)
for i in range(6):
 for j in range(3):a.text(j,i,str(counts[i,j]),ha='center',va='center',color='white' if counts[i,j]>47 else '#142e3d',fontsize=10)
a.set_xticks(np.arange(-.5,3,1),minor=True);a.set_yticks(np.arange(-.5,6,1),minor=True);a.grid(which='minor',color='white',linewidth=1);a.tick_params(which='both',length=0)
for sp in a.spines.values():sp.set_visible(False)
fig.subplots_adjust(left=.22,right=.98,top=.72,bottom=.08);fig.savefig(OUT / 'model_only_by_tier.pdf');plt.close(fig)
