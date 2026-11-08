from pathlib import Path
import os,sys,json
ROOT=Path(os.environ['ML1_PROJECT_ROOT']);OUT=ROOT/'results/benign_shift_v17';sys.path.insert(0,str(ROOT/'results/development_diagnostics_v1/_plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.18})
def read(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
def save(fig,name):
    for ext in ('png','svg'):fig.savefig(OUT/(name+'.'+ext),dpi=150,bbox_inches='tight')
    plt.close(fig)
f=read('findings.json');groups=f['primary_groups'];trans=read('paired_transitions.json');colors=['#478b73','#d58b48','#6a94bb']
fig,axes=plt.subplots(1,3,figsize=(15,5),sharey=True)
with np.load(OUT/'primary/score_curves.npz',allow_pickle=False) as a:
    for ax,cap in zip(axes,(2000,5000,10000)):
        for role,label,color in [('source','Danmini calibration','#478b73'),('held','Samsung held','#bd6749')]:
            v=np.sort(a[f'{role}_{cap}']);xx=np.linspace(0,1,601);tail=(len(v)-np.searchsorted(v,xx,side='left'))/len(v)*100;ax.plot(xx,np.where(tail>0,tail,np.nan),color=color,label=label)
        cut=float(a[f'cut_{cap}']);ax.axvline(cut,color='#333333',linestyle='--',label=f'Frozen cut {cut:.3f}');ax.axhline(1.2,color='#999999',linestyle=':');ax.set_yscale('log');ax.set_ylim(.001,105);ax.set_xlim(0,1);ax.set_title(f'Attack cap {cap:,}');ax.set_xlabel('Attack score');ax.legend(fontsize=8)
axes[0].set_ylabel('Benign rows with score >= x (%)');fig.suptitle('Source / held benign tails | same fitset, three model sizes');fig.text(.5,.015,'Dashed vertical lines: frozen source cutoffs. Zero tails omitted on log scale. No new cutoff selected.',ha='center',fontsize=9);fig.tight_layout(rect=(0,.055,1,.93));save(fig,'01_score_tails')
names=lambda s:s.split('_')[0];rows=sorted(trans,key=lambda r:r['new_FP']-r['old_FP'],reverse=True);y=np.arange(len(rows));fig,ax=plt.subplots(figsize=(13,10));ax.barh(y,[r['added_FP'] for r in rows],color='#bd6749',label='Added FP');ax.barh(y,[-r['resolved_FP'] for r in rows],color='#478b73',label='Resolved FP (left)');ax.scatter([r['added_FP']-r['resolved_FP'] for r in rows],y,color='#333333',s=20,label='Net FP change',zorder=3);ax.axvline(0,color='#888888');ax.set_yticks(y,[names(r['held'])+' <- '+names(r['calibration']) for r in rows],fontsize=9);ax.invert_yaxis();ax.set_xlabel('Rows per direction | resolved FP shown to the left');ax.set_title('2k to 10k | false alerts entering and leaving, all 20 directions');ax.legend(loc='lower right');fig.tight_layout();save(fig,'02_transitions')
fig,axes=plt.subplots(1,2,figsize=(15,6));x=np.arange(4);labels=[r['group'].replace('_',' ')+'\nn='+format(r['rows'],',') for r in groups]
fields=[('selected_benign_effective_fraction','Selected fit benign'),('full_fit_benign_effective_fraction','All fit benign'),('attack_10000_effective_fraction','10k fit attack')]
for j,(field,label) in enumerate(fields):
    bars=axes[0].bar(x+(j-1)*.25,[100*(r[field] or 0) for r in groups],width=.24,color=colors[j],label=label);axes[0].bar_label(bars,fmt='%.1f',padding=2,fontsize=8)
for j,(field,label) in enumerate([('selected_outside_minmax_any_fraction','Outside selected min/max'),('full_outside_minmax_any_fraction','Outside full min/max')]):
    bars=axes[1].bar(x+(j-.5)*.36,[100*(r[field] or 0) for r in groups],width=.35,color=colors[j],label=label);axes[1].bar_label(bars,fmt='%.1f',padding=2,fontsize=8)
for ax in axes:ax.set_xticks(x,labels,fontsize=8);ax.set_ylabel('% of group rows');ax.set_ylim(0,118);ax.legend(loc='upper center',bbox_to_anchor=(.5,1.23),fontsize=9)
axes[0].set_title('Exact pattern matches after mask');axes[1].set_title('At least one of 85 active features outside benign range');fig.suptitle('Primary pair | fit3 references only | benign sample unchanged',y=1.03);fig.text(.5,.015,'Exact non-match and marginal range violations are descriptive coverage checks; they do not prove causality or out-of-distribution detection.',ha='center',fontsize=9);fig.tight_layout(rect=(0,.055,1,.95));save(fig,'03_primary_coverage');print('Rendered three diagnostic figures.')
